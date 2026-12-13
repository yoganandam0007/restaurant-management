"""Billing, invoicing, payment processing, and PDF/Excel report exports."""

import io
from datetime import datetime, date, time, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, send_file
from flask_login import login_required
from sqlalchemy import func

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table as RLTable, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

from app.models import db, Order, OrderItem, Invoice, MenuItem, MenuCategory, utcnow
from app.utils import generate_invoice_number, get_tax_rate, get_restaurant_info, role_required

billing_bp = Blueprint('billing', __name__, url_prefix='/billing')


@billing_bp.route('/')
@login_required
def invoices_list():
    status_filter = request.args.get('status', '').strip()
    query = Invoice.query
    if status_filter:
        query = query.filter_by(payment_status=status_filter)
    invoices = query.order_by(Invoice.issued_at.desc()).all()

    # Orders without an invoice yet
    unbilled_orders = Order.query.filter(
        Order.status != 'cancelled',
        ~Order.invoice.has(),
    ).order_by(Order.created_at.desc()).all()

    total_paid = sum(i.final_amount for i in invoices if i.payment_status == 'paid')
    total_pending = sum(i.final_amount for i in invoices if i.payment_status == 'pending')

    return render_template(
        'billing/list.html',
        invoices=invoices,
        unbilled_orders=unbilled_orders,
        status_filter=status_filter,
        total_paid=round(total_paid, 2),
        total_pending=round(total_pending, 2),
    )


@billing_bp.route('/generate/<int:order_id>', methods=['POST'])
@login_required
def generate_invoice(order_id):
    order = db.get_or_404(Order, order_id)
    if order.invoice:
        flash('Invoice already exists for this order.', 'info')
        return redirect(url_for('billing.view_invoice', invoice_id=order.invoice.id))

    if order.status == 'cancelled':
        flash('Cannot generate an invoice for a cancelled order.', 'warning')
        return redirect(url_for('main.order_detail', order_id=order.id))

    order.recalculate_total()
    tax_rate = get_tax_rate()
    try:
        discount = max(0.0, float(request.form.get('discount_amount', '0') or '0'))
    except ValueError:
        discount = 0.0

    subtotal = order.total_amount
    discount = min(discount, subtotal)
    taxable = max(0.0, subtotal - discount)
    tax_amount = round(taxable * (tax_rate / 100.0), 2)
    final_amount = round(taxable + tax_amount, 2)

    invoice = Invoice(
        invoice_number=generate_invoice_number(),
        order_id=order.id,
        total_amount=subtotal,
        tax_amount=tax_amount,
        discount_amount=round(discount, 2),
        final_amount=final_amount,
        payment_status='pending',
    )
    db.session.add(invoice)
    db.session.commit()
    flash(f'Invoice {invoice.invoice_number} generated.', 'success')
    return redirect(url_for('billing.view_invoice', invoice_id=invoice.id))


@billing_bp.route('/invoice/<int:invoice_id>')
@login_required
def view_invoice(invoice_id):
    invoice = db.get_or_404(Invoice, invoice_id)
    return render_template('billing/invoice.html', invoice=invoice,
                           payment_methods=Order.PAYMENT_METHODS)


@billing_bp.route('/invoice/<int:invoice_id>/pay', methods=['POST'])
@login_required
def pay_invoice(invoice_id):
    invoice = db.get_or_404(Invoice, invoice_id)
    method = request.form.get('payment_method', 'cash')
    valid_methods = [m[0] for m in Order.PAYMENT_METHODS]
    if method not in valid_methods:
        method = 'cash'

    invoice.payment_method = method
    invoice.payment_status = 'paid'
    invoice.paid_at = utcnow()

    order = invoice.order
    order.payment_method = method
    order.payment_status = 'paid'
    if order.status != 'completed':
        order.status = 'completed'
        order.completed_at = utcnow()
    if order.table and order.table.status == 'occupied':
        order.table.status = 'available'

    db.session.commit()
    flash(f'Payment of {get_restaurant_info()["currency"]}{invoice.final_amount:.2f} recorded via {method.upper()}.', 'success')
    return redirect(url_for('billing.view_invoice', invoice_id=invoice.id))


@billing_bp.route('/invoice/<int:invoice_id>/pdf')
@login_required
def invoice_pdf(invoice_id):
    invoice = db.get_or_404(Invoice, invoice_id)
    info = get_restaurant_info()
    currency = 'Rs. ' if info['currency'] == '₹' else info['currency']

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('TitleStyle', parent=styles['Heading1'],
                                 textColor=colors.HexColor('#9a3412'), spaceAfter=4)
    elements = [
        Paragraph(info['name'], title_style),
        Paragraph(f"{info['address']}<br/>Phone: {info['phone']} | Email: {info['email']}<br/>GSTIN: {info['gst_number']}",
                  styles['Normal']),
        Spacer(1, 12),
        Paragraph(f"<b>INVOICE: {invoice.invoice_number}</b>", styles['Heading2']),
        Paragraph(
            f"Order: {invoice.order.order_number} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"Issued: {invoice.issued_at.strftime('%Y-%m-%d %H:%M')} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"Status: {invoice.payment_status.upper()}",
            styles['Normal'],
        ),
    ]
    if invoice.order.customer:
        elements.append(Paragraph(f"Customer: {invoice.order.customer.full_name} ({invoice.order.customer.phone})",
                                  styles['Normal']))
    if invoice.order.table:
        elements.append(Paragraph(f"Table: {invoice.order.table.table_number}", styles['Normal']))
    elements.append(Spacer(1, 12))

    data = [['Item', 'Qty', 'Unit Price', 'Amount']]
    for item in invoice.order.items:
        data.append([
            item.menu_item.name if item.menu_item else 'Item',
            str(item.quantity),
            f'{currency}{item.price:.2f}',
            f'{currency}{item.subtotal:.2f}',
        ])
    data.append(['', '', 'Subtotal', f'{currency}{invoice.total_amount:.2f}'])
    if invoice.discount_amount > 0:
        data.append(['', '', 'Discount', f'-{currency}{invoice.discount_amount:.2f}'])
    data.append(['', '', 'Tax', f'{currency}{invoice.tax_amount:.2f}'])
    data.append(['', '', 'TOTAL', f'{currency}{invoice.final_amount:.2f}'])

    table = RLTable(data, colWidths=[90 * mm, 22 * mm, 32 * mm, 32 * mm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#9a3412')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, len(invoice.order.items)), 0.5, colors.grey),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('FONTNAME', (2, -1), (-1, -1), 'Helvetica-Bold'),
        ('BACKGROUND', (2, -1), (-1, -1), colors.HexColor('#ffedd5')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 20))
    elements.append(Paragraph('Thank you for dining with us!', styles['Italic']))

    doc.build(elements)
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name=f'{invoice.invoice_number}.pdf',
                     mimetype='application/pdf')


# ---------------------------------------------------------------------------
# Reports & Exports
# ---------------------------------------------------------------------------

@billing_bp.route('/reports')
@login_required
def reports():
    total_revenue = db.session.query(func.coalesce(func.sum(Invoice.final_amount), 0.0)).filter(
        Invoice.payment_status == 'paid'
    ).scalar() or 0.0
    total_orders = Order.query.count()
    completed_orders = Order.query.filter_by(status='completed').count()
    avg_order = (total_revenue / completed_orders) if completed_orders else 0.0

    # Sales by category
    category_sales = db.session.query(
        MenuCategory.name,
        func.sum(OrderItem.quantity).label('units'),
        func.sum(OrderItem.quantity * OrderItem.price).label('revenue'),
    ).join(MenuItem, MenuItem.category_id == MenuCategory.id) \
     .join(OrderItem, OrderItem.menu_item_id == MenuItem.id) \
     .group_by(MenuCategory.name) \
     .order_by(func.sum(OrderItem.quantity * OrderItem.price).desc()).all()

    return render_template(
        'billing/reports.html',
        summary={
            'total_revenue': round(float(total_revenue), 2),
            'total_orders': total_orders,
            'completed_orders': completed_orders,
            'avg_order': round(float(avg_order), 2),
        },
        category_sales=category_sales,
    )


@billing_bp.route('/reports/export/excel')
@login_required
def export_sales_excel():
    wb = Workbook()
    ws = wb.active
    ws.title = 'Sales Invoices'

    headers = ['Invoice #', 'Order #', 'Customer', 'Table', 'Subtotal', 'Discount', 'Tax', 'Final Amount',
               'Method', 'Status', 'Issued At', 'Paid At']
    ws.append(headers)

    header_fill = PatternFill(start_color='9A3412', end_color='9A3412', fill_type='solid')
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')

    invoices = Invoice.query.order_by(Invoice.issued_at.desc()).all()
    for inv in invoices:
        ws.append([
            inv.invoice_number,
            inv.order.order_number if inv.order else '',
            inv.order.customer.full_name if inv.order and inv.order.customer else 'Walk-in',
            inv.order.table.table_number if inv.order and inv.order.table else 'Takeaway',
            inv.total_amount,
            inv.discount_amount,
            inv.tax_amount,
            inv.final_amount,
            (inv.payment_method or '').upper(),
            inv.payment_status.upper(),
            inv.issued_at.strftime('%Y-%m-%d %H:%M') if inv.issued_at else '',
            inv.paid_at.strftime('%Y-%m-%d %H:%M') if inv.paid_at else '',
        ])

    for col in ws.columns:
        max_len = max(len(str(c.value or '')) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 28)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return send_file(
        output,
        as_attachment=True,
        download_name=f'restaurant_sales_report_{date.today().isoformat()}.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )


@billing_bp.route('/reports/export/pdf')
@login_required
def export_sales_pdf():
    info = get_restaurant_info()
    currency = 'Rs. ' if info['currency'] == '₹' else info['currency']
    invoices = Invoice.query.order_by(Invoice.issued_at.desc()).all()
    total_paid = sum(i.final_amount for i in invoices if i.payment_status == 'paid')

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=14 * mm, leftMargin=14 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(f"{info['name']} — Sales Report", styles['Title']),
        Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Total Invoices: {len(invoices)} | Total Paid: {currency}{total_paid:.2f}",
                  styles['Normal']),
        Spacer(1, 14),
    ]

    data = [['Invoice #', 'Order #', 'Date', 'Method', 'Status', 'Final Amount']]
    for inv in invoices:
        data.append([
            inv.invoice_number,
            inv.order.order_number if inv.order else '',
            inv.issued_at.strftime('%Y-%m-%d') if inv.issued_at else '',
            (inv.payment_method or '-').upper(),
            inv.payment_status.upper(),
            f'{currency}{inv.final_amount:.2f}',
        ])

    t = RLTable(data, colWidths=[38 * mm, 38 * mm, 24 * mm, 22 * mm, 24 * mm, 30 * mm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#9a3412')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),
        ('ALIGN', (5, 0), (5, -1), 'RIGHT'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#fff7ed')]),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    elements.append(t)
    doc.build(elements)
    buffer.seek(0)
    return send_file(buffer, as_attachment=True,
                     download_name=f'restaurant_sales_report_{date.today().isoformat()}.pdf',
                     mimetype='application/pdf')
