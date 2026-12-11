const REVIEW_ACTIONS = new Set(["request", "reject", "approve"]);

export function bindReviewActions(root, findVendor, onReview) {
  root.addEventListener("click", (event) => {
    const target = event.target;
    if (!target || typeof target.closest !== "function") return;
    const button = target.closest("button[data-action]");
    if (!button || button.disabled || !root.contains(button)) return;
    const card = button.closest("article[data-vendor-uid]");
    const action = button.dataset?.action;
    if (!card || !REVIEW_ACTIONS.has(action)) return;
    const vendor = findVendor(card.dataset.vendorUid);
    if (!vendor) return;
    event.preventDefault?.();
    onReview(vendor, action);
  });
}