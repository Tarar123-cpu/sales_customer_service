document.addEventListener("DOMContentLoaded", function () {

    // SALES CHART
    const salesCtx = document.getElementById("salesChart");

    if (salesCtx) {
        new Chart(salesCtx, {
            type: 'line',
            data: {
                labels: salesMonths,
                datasets: [{
                    label: "Monthly Sales (PKR)",
                    data: salesData,
                    borderWidth: 3
                }]
            }
        });
    }

    // COMPLAINT STATUS PIE
    const complaintCtx = document.getElementById("complaintChart");

    if (complaintCtx) {
        new Chart(complaintCtx, {
            type: 'pie',
            data: {
                labels: ["Resolved", "In Progress", "Pending"],
                datasets: [{
                    data: complaintData
                }]
            }
        });
    }
});
