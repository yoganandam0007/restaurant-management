// Shared helper JavaScript for Restaurant Management System

document.addEventListener('DOMContentLoaded', () => {
    // Auto-dismiss non-danger flash alerts after 5 seconds
    document.querySelectorAll('.alert-dismissible.auto-fade').forEach((el) => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(el);
            bsAlert.close();
        }, 5000);
    });
});
