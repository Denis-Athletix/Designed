# Commerce

Trace the applicable steps from product discovery to purchase and follow-up. Use [User journeys](ux.md) for the full task, including UX-02 for selection and decision context. Use TRACK-01 in [Workflows](workflows.md) for delivery status. Use sandbox transactions for checks that could place orders or charge a payment method.

## Browsing and comparison

### CATALOG-01 — Product listings and comparison details

- **When** — Shoppers browse or compare products in an image-led grid.
- **Avoid** — Stacking a decorative wrapper around every image and metadata block when spacing already groups each listing. Avoid using hover as the only route to additional product information.
- **Do** — Consider a shared page surface with no per-product border when aligned images, metadata, and clear gaps already define each listing. Align the name, current price, rating with its count, and key specs with the image edge. Include ratings and specs when available and useful for comparison. Retain a distinct container when it helps separate products or their controls. For hover, consider a subtle surface change or a useful second photo while keeping keyboard focus visible and material details accessible on touch.
- **Verify** — Compare the grid at narrow and wide widths. Compare several listings, including missing ratings or specs. Check that each image, price, and decision detail is easy to associate with its product. Test hover, focus, and touch, including listings with no second photo. With a borderless layout, verify that targets and keyboard focus still identify the intended product.

### CATALOG-02 — Quick view and add from the grid

- **When** — Repeated trips from the grid to product pages disrupt browsing, comparison, or adding items. Also apply this rule when quick view or add is available.
- **Avoid** — Hover-only actions, losing the grid position or silently choosing a variant.
- **Do** — Consider quick view or add if it resolves observed friction. Make available actions usable by touch and keyboard. Show the details needed for the purchase decision and link to the full product page. Add directly only if the item and variant are unambiguous. Otherwise, let shoppers choose and review the variant using UX-02. Keep filters and scroll position, and return focus to the entry control when closing quick view.
- **Verify** — Test the supported grid actions with filters applied. If quick view is available, open and dismiss it. Add a chosen variant and check focus, position, item, and cart confirmation.

### CATALOG-03 — Recently viewed products

- **When** — Shoppers revisit products across pages or browsing sessions.
- **Avoid** — Exposing another person’s history, inferring interest from items never opened or making history required for navigation.
- **Do** — Consider an optional recently viewed list if it helps shoppers resume. Limit history to the intended account or session and keep account history out of signed-out views. Make the list easy to clear or dismiss. Keep normal browsing routes available.
- **Verify** — Revisit items, clear the list, sign out and switch accounts on a shared device. Check the displayed history matches the active scope.

## Product decisions

Use [UX-02](ux.md#ux-02--decision-context-before-commitment) for material purchase details and [UX-15](ux.md#ux-15--relevant-social-proof-at-the-decision) for relevant customer reviews or photos. When shoppers open reviews or specifications, use [UX-04](ux.md#ux-04--keep-progress-through-back-and-resume) to preserve choices and the route back to purchase.

### PRODUCT-01 — Variant previews that represent the choice

- **When** — Color, pattern, or material changes how the product looks.
- **Avoid** — Using a flat color alone for distinct patterns or materials, or leaving photos and purchase details on the previous variant.
- **Do** — Use representative thumbnails of the actual pattern or material where available. Label variant names and expose selection and availability beyond color. Match imagery, price, and availability to the selected variant where known. Explain any limits in the preview. Apply UX-02 for selection and review.
- **Verify** — Select similar patterns and materials by touch and keyboard, including an unavailable variant and one without variant media. Check active labels, photos, price and cart item.

### PRODUCT-02 — Interactive demonstration with an equivalent route

- **When** — Trying a product behavior answers a purchase question that static copy or images leave open.
- **Avoid** — Autoplay that takes over the page, a demo that surprises users with a real action or a demonstration accessible only through a gesture.
- **Do** — Let users start, pause, reset and exit where applicable. Start from a recognizable example and keep the changed input and resulting state visible together when they explain the behavior. Apply HOVER-01 if a card or option controls a preview in another region. Label simulated behavior and use sample data. Provide a usable alternative covering the same decision, such as a text walkthrough with annotated stills. Keep purchase details available while the demo loads or fails.
- **Verify** — Try the demo with keyboard and touch. Change an input and identify the corresponding result. Pause or leave it midway and confirm that purchase details and selection remain available. Check motion settings, blocked media, and whether the alternative answers the same purchase question.

### PRODUCT-03 — Current price and substantiated savings

- **When** — A product shows an original price, savings, or a bundle price alongside the payable price.
- **Avoid** — Making a reference price look payable, claiming savings against an unsupported baseline or hiding conditions that change the price.
- **Do** — Emphasize the current price and label any original or comparison price. Show savings only against a supported baseline for the same currency and offer terms. Name the comparison basis for bundles, such as the same items priced individually. Distinguish one-time and subscription prices and show relevant conditions beside each.
- **Verify** — Compare the display with the applicable prices and terms. Change variant, region or purchase type and check that all affected prices, savings and labels update together.

### BUNDLE-01 — Build and change a bundle

- **When** — Shoppers choose a bundle size and fill it with eligible items.
- **Avoid** — Unclear slot counts, silently dropping items after a size change or applying a different price or subscription term during checkout.
- **Do** — Show bundle sizes, filled and remaining slots, item restrictions, and what qualifies for the offer. Preserve compatible choices when size or contents change and explain any required removals or replacements before proceeding. Keep the bundle price, currency and any savings current. Show one-time and subscription choices with their prices, renewal frequency and terms before adding. Apply UX-02 before commitment.
- **Verify** — Fill a bundle, change its size both ways, replace an item and switch purchase types. Check retained items, eligibility, slot counts, totals, and subscription terms through checkout.

## Cart and offers

Use [UX-16](ux.md#ux-16--recommendations-that-fit-the-current-task) for compatible suggestions based on the current selection. Use [UX-08](ux.md#ux-08--informed-consent-and-exit) for optional extras shoppers can add or remove in the cart or checkout.

### CART-01 — Confirmation without interrupting browsing

- **When** — Shoppers often add multiple items or continue browsing after adding one.
- **Avoid** — Redirecting after each add, showing a confirmation that disappears before users notice it, or counting the same pending request twice.
- **Do** — Keep shoppers at their current position. On success, show which item or variant was added, update the cart count to match, and offer “View cart.” Keep confirmation available long enough to read or use. A cart-first flow can suit tasks focused on completing a single-item purchase.
- **Verify** — Add multiple items, including variants, and confirm position, notification, and cart counts. Test slow and failed requests and a quick double tap. Check that a deliberate second add still works where supported.

### CART-02 — Predictable cart placement

- **When** — Shoppers need to reach the cart from catalog, product, or other shopping pages.
- **Avoid** — Moving the cart between views or placing it where shoppers must hunt for it without evidence that the location works.
- **Do** — Follow familiar shopping navigation for the platform and audience. The trailing end of a store header is a common starting point on the desktop web. Use a recognizable control with an accessible name. Keep the cart's position consistent within each layout and provide a predictable path on mobile.
- **Verify** — Ask representative users to find the cart from a catalog and a product page at supported widths. Check access after scrolling, by keyboard, and with an empty or populated cart.

### QUANTITY-01 — Repeated adjustments

- **When** — Shoppers may order many units with a stepper.
- **Avoid** — Requiring dozens of taps or letting a held control run past release or stock limits.
- **Do** — Offer precise entry for large quantities. Keep a normal tap to one step. If hold-to-repeat is useful, delay repetition, cap acceleration and stop on release, cancellation or lost focus. Keep price, quantity and limits synchronized.
- **Verify** — Tap, hold, drag away and interrupt at both bounds. Check the final quantity and total against the cart.

### PROMO-01 — Consistent conditions and numeric promises

- **When** — An offer, benefit, or allowance has qualifying conditions, or a numeric promise such as a usage quota appears across screens or states.
- **Avoid** — Showing conflicting values or qualifying conditions, counting excluded activity, or implying an unavailable benefit is attainable. Avoid stale progress and treating an unknown value as zero or a confirmed result.
- **Do** — Use the same eligibility rules and calculation across the journey. State applicable conditions near the claim, including region, account tier, exclusions, units, currency, or time period where relevant. Show progress or the amount remaining when the threshold is known and reachable. Recalculate when relevant inputs change, such as cart items, quantities, discounts, region, or currency. Explain any loss of eligibility. Label estimates and say what input is needed when a value is unknown. Keep rounding consistent where precision serves the same purpose. If precision differs, ensure the display and outcome still agree about whether the threshold was met. For example, keep the same qualifying spend and cart currency from offer to checkout. Use the same export limit, definition of a counted export, and reset period on a plan card and a usage screen.
- **Verify** — Trace the claim from first mention to outcome. Compare conditions, eligibility, units, currency, and values under the same inputs. When there is a threshold, cross it in both directions. Check values that round to the threshold and include excluded items or activity where applicable. Change applicable inputs such as discounts, region, currency, account, or reset period. Check that the interface labels unknowns and updates any progress indicator. Confirm that the applied benefit or enforced limit matches the claim. For a spend offer, also check the final total.

### PROMO-02 — Optional rewards and signup offers

- **When** — A store offers points, credit, or an incentive tied to email signup, enrollment, or checkout.
- **Avoid** — Making the offer look required, silently applying rewards, requiring a gesture or game to claim them, or claiming success when eligibility or delivery is unconfirmed.
- **Do** — State the value, conditions, and required signup or consent before users act. Distinguish joining, earning, and redeeming when they have different consequences. Offer a clearly named claim control that works with keyboard, touch, and assistive technology. Give users a clear way to decline or dismiss and continue their task. Confirm an outcome only when known. If a claim fails, explain the result and offer an available retry or exit. At checkout, show applied credit in the summary, update the payable total, and let users undo the choice before paying. Apply PROMO-01 to eligibility.
- **Verify** — Claim and decline the offer using supported inputs and continue the original task. Simulate an ineligible or failed claim and check the visible and announced outcome. In a sandbox, apply and remove a checkout reward, then check the total and payment amount. Complete the purchase without the reward.

## Checkout and billing

### CHECKOUT-02 — Guest checkout and separate consent

- **When** — Shoppers can buy and use the purchase without an account, even if checkout currently requires registration.
- **Avoid** — Forcing unnecessary account creation, requiring marketing consent, burying guest checkout behind sign-in, or confusing receipt email with marketing consent.
- **Do** — Offer a clear guest route alongside sign-in when an account is optional. If the purchase requires an account, explain why before asking shoppers to register. Request only the information needed for the purchase. Keep marketing consent optional and unselected. Offer optional account creation without interrupting the purchase, such as after confirmation. Use UX-02 to make material purchase choices clear, editable, and consistent through review and payment.
- **Verify** — Start signed out, decline marketing, and complete a guest purchase in a sandbox. Check receipt access and confirm that the order creates no account or marketing subscription without consent.

### CHECKOUT-01 — Review the amount before paying

- **When** — Shipping, promotions, taxes or add-ons can alter a purchase.
- **Avoid** — A low headline price followed by undisclosed fees, stale delivery estimates or a pay button showing a different total.
- **Do** — Show known charges early. Ask for the minimum information needed to estimate variable costs. Label estimates and update them when the destination or quantity changes. Keep the order summary accessible at payment. Place the current payable amount with currency in the final action or immediately beside it. Use a label that identifies the commitment, such as “Pay $42.00” or “Place order” beside the total. Show the amount due now and any material later or recurring charges separately. Make changed totals apparent before commitment. State the expected arrival date or date range as soon as the destination and shipping method allow it. Label estimates and make changes to availability or timing apparent alongside changes to cost.
- **Verify** — Change the address, remove a discount and revise quantity. Compare line items, currency, the final action and its nearby amount, and the sandbox payment amount. Check that both the amount and action stay readable and associated with each other at narrow widths and enlarged text. Change delivery method or destination and check that the stated arrival and cost stay in agreement through payment.

### PAYMENT-01 — Card entry and express methods

- **When** — A checkout accepts cards alongside supported wallets.
- **Avoid** — Making wallet users fill out card fields, assuming every number has the same length or moving the caret to the end after an edit.
- **Do** — Surface eligible express methods before redundant fields. Use the payment provider’s supported controls. Accept formatted paste, group digits for the recognized format and allow correction in place. Defer incomplete-number errors until field exit or submission. If showing a recognized card brand helps users verify entry, update it from the current digits. Treat brand recognition as a hint separate from card validity.
- **Verify** — Use provider test values of different lengths. Paste with separators, replace a middle digit and switch methods. Check that only relevant fields block completion. Change the prefix of an incomplete test number and confirm that the brand cue updates without implying acceptance.

### PAYMENT-02 — One payment per intent

- **When** — A purchase can be submitted twice or its outcome can be delayed.
- **Avoid** — Treating a timeout as a decline, unlocking submission on a timer or relying on button styling alone.
- **Do** — Show a stable processing state immediately. Guard every submission route and use the payment service’s duplicate protection for the same intent. Confirm only from an authoritative result. For an unknown outcome, provide a status check before another charge. For a confirmed decline, explain the next available action.
- **Verify** — In a sandbox, double-click, press Enter during processing and drop a successful response. Check the charge count, receipt and safe recovery for both decline and uncertainty.

### BILLING-01 — Renewal and plan changes

- **When** — A subscriber reviews billing or changes a plan.
- **Avoid** — Hiding the next charge under the plan name or mixing a prorated charge today with the future rate.
- **Do** — Show next amount and date, payment method warnings and an update route. Separate today’s charge or credit from the recurring amount and effective date. Let users locate invoices by date, amount and status and retrieve available receipts. Show the trial end, first charge, and cancellation deadline when a trial converts to a paid plan. When a pre-charge reminder is supported, send it early enough for the offered cancellation route to remain usable. Apply UX-08 to cancellation.
- **Verify** — Compare an upgrade, scheduled downgrade and expiring payment method. Check the preview against the resulting test invoice and renewal schedule. Run a sandbox trial to its scheduled end. Check any supported reminder and confirm whether canceling before the cutoff prevents the charge.
