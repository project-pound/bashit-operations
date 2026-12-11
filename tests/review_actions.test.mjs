import assert from "node:assert/strict";
import test from "node:test";
import { bindReviewActions } from "../static/review_actions.mjs";

function harness() {
  const listeners = new Map();
  const vendor = { uid: "vendor-1", business_name: "Test Vendor" };
  const card = { dataset: { vendorUid: vendor.uid } };
  const root = {
    addEventListener(name, callback) { listeners.set(name, callback); },
    contains(button) { return button.inside === true; },
    dispatch(button) {
      let prevented = false;
      listeners.get("click")({
        target: { closest: (selector) => selector === "button[data-action]" ? button : null },
        preventDefault() { prevented = true; },
      });
      return prevented;
    },
  };
  const button = (action, { disabled = false, inside = true } = {}) => ({
    disabled,
    inside,
    dataset: { action },
    closest(selector) { return selector === "article[data-vendor-uid]" ? card : null; },
  });
  const called = [];
  bindReviewActions(root, (uid) => uid === vendor.uid ? vendor : null,
    (selectedVendor, action) => called.push([selectedVendor.uid, action]));
  return { root, button, called };
}

test("routes request, reject, and approve clicks to the review handler", () => {
  const { root, button, called } = harness();
  for (const action of ["request", "reject", "approve"]) {
    assert.equal(root.dispatch(button(action)), true);
  }
  assert.deepEqual(called, [
    ["vendor-1", "request"], ["vendor-1", "reject"], ["vendor-1", "approve"],
  ]);
});

test("ignores disabled, detached, unknown, and unresolved review actions", () => {
  const { root, button, called } = harness();
  root.dispatch(button("approve", { disabled: true }));
  root.dispatch(button("reject", { inside: false }));
  root.dispatch(button("unknown"));
  const unresolved = button("request");
  unresolved.closest = () => ({ dataset: { vendorUid: "unknown" } });
  root.dispatch(unresolved);
  assert.deepEqual(called, []);
});
test("operations page binds the review pane and renders all three active actions", async () => {
  const { readFile } = await import("node:fs/promises");
  const html = await readFile(new URL("../static/index.html", import.meta.url), "utf8");
  assert.ok(html.includes("bindReviewActions($('vendorsPane')"));
  for (const action of ["request", "reject", "approve"]) {
    assert.ok(html.includes(`type="button" data-action="${action}"`));
  }
});
test("catalog draft uses the declared pricingType value", async () => {
  const { readFile } = await import("node:fs/promises");
  const html = await readFile(new URL("../static/index.html", import.meta.url), "utf8");
  assert.ok(html.includes("pricing_type:pricingType"));
  assert.ok(!html.includes("item_type:'package',pricing_type,"));
});