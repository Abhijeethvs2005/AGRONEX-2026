/**
 * Format numeric values in Indian Rupee format.
 */
export function formatInr(amount) {
  if (typeof amount !== "number" || Number.isNaN(amount)) {
    return "₹0";
  }
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}
