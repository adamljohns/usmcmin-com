/*
 * Online checkout for usmcmin.com
 *
 * One place to turn checkout on. Paste a payment link (Stripe Payment Link,
 * Square checkout link, PayPal link, or any https checkout page) next to a
 * product below. Leave it empty and the page keeps showing what it shows today
 * ("Coming Soon", "Notify Me", "Checkout is not set up yet").
 *
 * On a page:
 *   data-checkout="key"            Buy button, written with display:none; shown with the link once the key has one
 *   data-checkout-off="key"        shown only while the key has no link (old buttons, badges, notes)
 *   data-checkout-on="key"         written with display:none; shown only once the key has a link (badges, notes)
 *
 * Paid downloads: the Stripe link sends the buyer to a thank-you page under
 * private/purchases/. Those pages and their PDFs are R2-only (never in this public
 * repo) and excluded from the deploy sync, like the private steward pages.
 */
(function () {
  var CHECKOUT_LINKS = {
    // books.html
    'real-man-pdf': '',          // REAL MAN: 31 Days in Proverbs, full PDF, $14.99 launch price
    'brotherhood-guide': 'https://buy.stripe.com/dRmaEXbgF7ZF6mI7fF6EU03', // Brotherhood Formation Guide, PDF, $19.99 launch price ($29.99 regular: swap in that link when launch ends). Stripe link is switched OFF until the 1.0 PDF is uploaded.

    // shop.html
    'crest-tee': '',             // Crest Tee, $32
    'watchman-dad-hat': '',      // Watchman Dad Hat, $28
    'kingdom-warrior-hoodie': '',// Kingdom Warrior Hoodie, $55
    'ezekiel-patch': '',         // Ezekiel 33:7 Patch, $9
    'warriors-journal': '',      // Warrior's Journal, $22
    'brotherhood-tee': '',       // Brotherhood Formation Tee, $32

    // pricing.html (paying ahead for sessions, booking stays on Cal.com)
    'single-session': 'https://buy.stripe.com/8x28wP4Shfs7bH26bB6EU00',        // Single Session, $75
    'four-session-package': 'https://buy.stripe.com/bJe00jdoNa7NaCY1Vl6EU01',  // 4-Session Package, $250
    'monthly-mentoring': 'https://buy.stripe.com/14A4gz5Wl93J6mIdE36EU02'      // Monthly Mentoring, $200 per month (use a subscription link)
  };

  function live(key) {
    var url = CHECKOUT_LINKS[key];
    return typeof url === 'string' && /^https:\/\/[^\s"'<>]+$/.test(url) ? url : '';
  }

  function apply() {
    var buy = document.querySelectorAll('[data-checkout]');
    for (var i = 0; i < buy.length; i++) {
      var url = live(buy[i].getAttribute('data-checkout'));
      if (url) {
        buy[i].setAttribute('href', url);
        buy[i].setAttribute('rel', 'noopener');
        buy[i].style.display = 'inline-flex';
      }
    }
    var off = document.querySelectorAll('[data-checkout-off]');
    for (var j = 0; j < off.length; j++) {
      if (live(off[j].getAttribute('data-checkout-off'))) off[j].style.display = 'none';
    }
    var on = document.querySelectorAll('[data-checkout-on]');
    for (var k = 0; k < on.length; k++) {
      if (live(on[k].getAttribute('data-checkout-on'))) on[k].style.display = '';
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', apply);
  else apply();
})();
