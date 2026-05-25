(() => {
  const CONFIGURATOR_PATH = '/pages/configurator';
  const CHECKOUT_EVENT_TYPES = new Set(['besu:checkout', 'besu-checkout']);

  if (!window.location.pathname.startsWith(CONFIGURATOR_PATH)) return;

  const iframe = document.querySelector('.besu-configurator-frame');
  if (!iframe) return;

  const iframeOrigin = new URL(iframe.getAttribute('src'), window.location.origin).origin;
  const allowedOrigins = new Set([iframeOrigin]);

  let isProcessingCheckout = false;

  const parseInteger = (value) => {
    const parsed = Number.parseInt(value, 10);
    return Number.isNaN(parsed) ? null : parsed;
  };

  const normalizeItems = (items) => {
    if (!Array.isArray(items)) return [];

    return items
      .map((item) => {
        const id = parseInteger(item?.id ?? item?.variantId);
        const quantity = Math.max(1, parseInteger(item?.quantity) || 1);

        if (!id) return null;

        const normalized = { id, quantity };

        if (item?.properties && typeof item.properties === 'object' && !Array.isArray(item.properties)) {
          normalized.properties = item.properties;
        }

        if (item?.selling_plan) {
          normalized.selling_plan = item.selling_plan;
        }

        return normalized;
      })
      .filter(Boolean);
  };

  const postReady = () => {
    if (!iframe.contentWindow) return;

    iframe.contentWindow.postMessage(
      {
        type: 'besu:shopify-ready',
        payload: {
          shopOrigin: window.location.origin,
          shopDomain: window.location.hostname,
          checkoutUrl: '/checkout',
          cartAddUrl: '/cart/add.js',
          cartClearUrl: '/cart/clear.js',
        },
      },
      iframeOrigin
    );
  };

  const sendCheckoutError = (message) => {
    if (!iframe.contentWindow) return;

    iframe.contentWindow.postMessage(
      {
        type: 'besu:checkout-error',
        payload: { message },
      },
      iframeOrigin
    );
  };

  iframe.addEventListener('load', postReady);

  window.addEventListener('message', async (event) => {
    if (!allowedOrigins.has(event.origin)) return;

    const data = event.data;
    if (!data || typeof data !== 'object') return;

    const eventType = data.type || data.event;
    if (!CHECKOUT_EVENT_TYPES.has(eventType)) return;

    if (isProcessingCheckout) return;

    const payload = data.payload && typeof data.payload === 'object' ? data.payload : data;
    const items = normalizeItems(payload.items);

    if (!items.length) {
      sendCheckoutError('No valid line items provided by configurator.');
      return;
    }

    isProcessingCheckout = true;

    try {
      // Ensure checkout starts from a clean configurator cart state unless explicitly disabled.
      if (payload.replaceCart !== false) {
        await fetch('/cart/clear.js', {
          method: 'POST',
          headers: { Accept: 'application/json' },
        });
      }

      const addResponse = await fetch('/cart/add.js', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
        },
        body: JSON.stringify({ items }),
      });

      if (!addResponse.ok) {
        throw new Error('Failed to add configurator items to cart.');
      }

      if (payload.note && typeof payload.note === 'string') {
        await fetch('/cart/update.js', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Accept: 'application/json',
          },
          body: JSON.stringify({ note: payload.note }),
        });
      }

      window.location.href = '/checkout';
    } catch (error) {
      console.error('Configurator checkout bridge error:', error);
      sendCheckoutError('Unable to start checkout. Please try again.');
      isProcessingCheckout = false;
    }
  });
})();
