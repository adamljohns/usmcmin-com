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
 */
(function () {
  var CHECKOUT_LINKS = {
    // books.html
    'real-man-pdf': '',          // REAL MAN: 31 Days in Proverbs, full PDF, $14.99 launch price

    // shop.html
    'crest-tee': '',             // Crest Tee, $32
    'watchman-dad-hat': '',      // Watchman Dad Hat, $28
    'kingdom-warrior-hoodie': '',// Kingdom Warrior Hoodie, $55
    'ezekiel-patch': '',         // Ezekiel 33:7 Patch, $9
    'warriors-journal': '',      // Warrior's Journal, $22
    'brotherhood-tee': '',       // Brotherhood Formation Tee, $32

    // pricing.html (paying ahead for sessions, booking stays on Cal.com)
    'single-session': '',        // Single Session, $75
    'four-session-package': '',  // 4-Session Package, $250
    'monthly-mentoring': ''      // Monthly Mentoring, $200 per month (use a subscription link)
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
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', apply);
  else apply();
})();
