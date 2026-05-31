(() => {
  const CONFIGURATOR_PATH = '/pages/configurator';
  const CHECKOUT_EVENT_TYPES = new Set(['besu:checkout', 'besu-checkout']);
  const ADD_TO_CART_EVENT_TYPES = new Set(['besu:add-to-cart', 'besu:add_to_cart', 'besu:addtocart']);

  if (!window.location.pathname.startsWith(CONFIGURATOR_PATH)) return;

  const iframe = document.querySelector('.besu-configurator-frame');
  if (!iframe) return;

  const iframeOrigin = new URL(iframe.getAttribute('src'), window.location.origin).origin;
  const allowedOrigins = new Set([iframeOrigin]);
  const DEBUG_KEY = '__besuBridgeDebug';
  const DEBUG_LIMIT = 150;
  const PRODUCT_CACHE_LIMIT = 250;
  const CHECKOUT_URL = '/checkout?skip_shop_pay=true';
  const CONFIGURATOR_HANDLE_PREFIX = 'configurator-';
  const CONFIGURATOR_VARIANT_MAP = {
    // Map configurator product IDs to Shopify variant IDs for deterministic checkout.
    // Example:
    // 'baseball-caps': 12345678901234,
  };

  let isProcessingCheckout = false;
  let productCatalogCache = null;
  const handleVariantCache = new Map();
  const handleProductCache = new Map();

  const getPayloadShape = (value) => {
    if (Array.isArray(value)) return { type: 'array', length: value.length };
    if (!value || typeof value !== 'object') return { type: typeof value };

    const shape = {};
    Object.keys(value)
      .slice(0, 50)
      .forEach((key) => {
        const field = value[key];
        if (Array.isArray(field)) {
          shape[key] = `array(${field.length})`;
        } else {
          shape[key] = typeof field;
        }
      });

    return shape;
  };

  const pushDebug = (stage, details = {}) => {
    const store = Array.isArray(window[DEBUG_KEY]) ? window[DEBUG_KEY] : [];
    const entry = {
      ts: new Date().toISOString(),
      stage,
      ...details,
    };

    store.push(entry);
    if (store.length > DEBUG_LIMIT) {
      store.splice(0, store.length - DEBUG_LIMIT);
    }

    window[DEBUG_KEY] = store;
    window.dispatchEvent(new CustomEvent('besu:bridge-debug', { detail: entry }));
    console.log('[BESU_BRIDGE_DEBUG]', entry);
  };

  window.besuBridgeDebug = {
    get: () => (Array.isArray(window[DEBUG_KEY]) ? window[DEBUG_KEY] : []),
    clear: () => {
      window[DEBUG_KEY] = [];
    },
  };

  const parseInteger = (value) => {
    const parsed = Number.parseInt(value, 10);
    return Number.isNaN(parsed) ? null : parsed;
  };

  const isTrustedCheckoutUrl = (value) => {
    if (typeof value !== 'string' || !value.trim()) return false;

    const raw = value.trim();
    if (raw.startsWith('/checkout')) return true;

    try {
      const url = new URL(raw);
      if (url.protocol !== 'https:') return false;

      const hostname = url.hostname.toLowerCase();
      const currentHostname = window.location.hostname.toLowerCase();
      return hostname === currentHostname || hostname.endsWith('.myshopify.com');
    } catch {
      return false;
    }
  };

  const parseVariantId = (value) => {
    if (value == null) return null;

    if (typeof value === 'string') {
      // Supports GraphQL GID values like gid://shopify/ProductVariant/1234567890
      const gidMatch = value.match(/ProductVariant\/(\d+)$/);
      if (gidMatch) return parseInteger(gidMatch[1]);
    }

    return parseInteger(value);
  };

  const normalizeText = (value) => {
    return String(value || '')
      .toLowerCase()
      .replace(/\.glb$/g, '')
      .replace(/[^a-z0-9\s-]/g, ' ')
      .replace(/[-_]+/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  };

  const toHandleCandidate = (value) => {
    return String(value || '')
      .toLowerCase()
      .replace(/\.glb$/g, '')
      .replace(/[^a-z0-9\s-]/g, ' ')
      .replace(/[-_\s]+/g, '-')
      .replace(/-+/g, '-')
      .replace(/^-|-$/g, '')
      .trim();
  };

  const isConfiguratorCheckoutPayload = (item, payload, payloadContext) => {
    const sources = [
      item?.source,
      item?.Source,
      item?.attributes?.Source,
      item?.properties?.Source,
      payload?.source,
      payload?.Source,
      payloadContext?.source,
      payloadContext?.Source,
    ]
      .filter(Boolean)
      .map((value) => normalizeText(value));

    return sources.some((value) => value.includes('besu configurator')) || payload?.checkout === true;
  };

  const configuratorHandleFor = (value) => {
    const handle = toHandleCandidate(value);
    if (!handle) return null;
    return handle.startsWith(CONFIGURATOR_HANDLE_PREFIX) ? handle : `${CONFIGURATOR_HANDLE_PREFIX}${handle}`;
  };

  const firstAvailableVariantId = (product) => {
    if (!product || !Array.isArray(product.variants)) return null;

    const availableVariant = product.variants.find((variant) => variant && variant.available !== false);
    const candidate = availableVariant || product.variants[0];
    return parseVariantId(candidate?.id);
  };

  const fetchProductByHandle = async (rawHandle) => {
    const handle = String(rawHandle || '').trim();
    if (!handle) return null;
    if (handleProductCache.has(handle)) return handleProductCache.get(handle);

    try {
      const response = await fetch(`/products/${handle}.js`, {
        method: 'GET',
        headers: { Accept: 'application/json' },
      });

      if (!response.ok) {
        handleProductCache.set(handle, null);
        handleVariantCache.set(handle, null);
        return null;
      }

      const product = await response.json();
      handleProductCache.set(handle, product);
      handleVariantCache.set(handle, firstAvailableVariantId(product));
      return product;
    } catch (error) {
      pushDebug('variant_lookup_handle_failed', {
        handle,
        error: String(error),
      });
      return null;
    }
  };

  const fetchVariantByHandle = async (rawHandle) => {
    const handle = String(rawHandle || '').trim();
    if (!handle) return null;
    if (handleVariantCache.has(handle)) return handleVariantCache.get(handle);

    const product = await fetchProductByHandle(handle);
    return firstAvailableVariantId(product);
  };

  const fetchProductCatalog = async () => {
    if (Array.isArray(productCatalogCache)) return productCatalogCache;

    try {
      const response = await fetch(`/products.json?limit=${PRODUCT_CACHE_LIMIT}`, {
        method: 'GET',
        headers: { Accept: 'application/json' },
      });

      if (!response.ok) return [];

      const payload = await response.json();
      const products = Array.isArray(payload?.products) ? payload.products : [];
      productCatalogCache = products;
      return products;
    } catch (error) {
      pushDebug('variant_lookup_catalog_failed', {
        error: String(error),
      });
      return [];
    }
  };

  const resolveVariantByTitle = async (rawTitle) => {
    const title = normalizeText(rawTitle);
    if (!title) return null;

    const titleAsHandle = toHandleCandidate(rawTitle);
    if (titleAsHandle) {
      const byHandle = await fetchVariantByHandle(titleAsHandle);
      if (byHandle) return byHandle;
    }

    const products = await fetchProductCatalog();
    if (!products.length) return null;

    const exactMatch = products.find((product) => normalizeText(product?.title) === title);
    if (exactMatch) return firstAvailableVariantId(exactMatch);

    const partialMatch = products.find((product) => {
      const productTitle = normalizeText(product?.title);
      return productTitle.includes(title) || title.includes(productTitle);
    });

    if (partialMatch) return firstAvailableVariantId(partialMatch);

    return null;
  };

  const optionValueFrom = (source, keys) => {
    if (!source || typeof source !== 'object') return null;

    for (const key of keys) {
      const value = source[key];
      if (value != null && String(value).trim()) return String(value).trim();
    }

    return null;
  };

  const buildOptionSelections = (item, payload, payloadContext) => {
    const optionSources = [
      item?.options,
      item?.selectedOptions,
      item?.selected_options,
      item?.variantOptions,
      item?.variant_options,
      payload?.options,
      payload?.selectedOptions,
      payload?.selected_options,
      payloadContext?.options,
      payloadContext?.selectedOptions,
      payloadContext?.selected_options,
    ].filter((source) => source && typeof source === 'object');

    const selection = {};

    optionSources.forEach((source) => {
      if (Array.isArray(source)) {
        source.forEach((option) => {
          const name = option?.name ?? option?.label ?? option?.optionName ?? option?.option_name;
          const value = option?.value ?? option?.optionValue ?? option?.option_value;
          if (name != null && value != null) selection[normalizeText(name)] = normalizeText(value);
        });
        return;
      }

      Object.entries(source).forEach(([name, value]) => {
        if (value != null && String(value).trim()) selection[normalizeText(name)] = normalizeText(value);
      });
    });

    const directOptions = {
      size: optionValueFrom(item, ['size', 'selectedSize', 'selected_size']) ??
        optionValueFrom(payload, ['size', 'selectedSize', 'selected_size']) ??
        optionValueFrom(payloadContext, ['size', 'selectedSize', 'selected_size']),
      color: optionValueFrom(item, ['color', 'colour', 'selectedColor', 'selected_color']) ??
        optionValueFrom(payload, ['color', 'colour', 'selectedColor', 'selected_color']) ??
        optionValueFrom(payloadContext, ['color', 'colour', 'selectedColor', 'selected_color']),
      style: optionValueFrom(item, ['style', 'selectedStyle', 'selected_style']) ??
        optionValueFrom(payload, ['style', 'selectedStyle', 'selected_style']) ??
        optionValueFrom(payloadContext, ['style', 'selectedStyle', 'selected_style']),
    };

    Object.entries(directOptions).forEach(([name, value]) => {
      if (value) selection[name] = normalizeText(value);
    });

    return selection;
  };

  const resolveVariantFromProductOptions = (product, optionSelections) => {
    if (!product || !Array.isArray(product.variants) || !optionSelections || !Object.keys(optionSelections).length) {
      return null;
    }

    const optionNames = Array.isArray(product.options)
      ? product.options.map((option) => normalizeText(option?.name ?? option)).filter(Boolean)
      : [];

    const variants = product.variants.filter((variant) => variant && variant.available !== false);
    const candidates = variants.length ? variants : product.variants;

    const matchedVariant = candidates.find((variant) => {
      const variantOptions = [variant.option1, variant.option2, variant.option3].map(normalizeText);

      return Object.entries(optionSelections).every(([selectedName, selectedValue]) => {
        if (!selectedValue) return true;

        const optionIndex = optionNames.findIndex((optionName) => optionName === selectedName);
        if (optionIndex >= 0) return variantOptions[optionIndex] === selectedValue;

        return variantOptions.includes(selectedValue);
      });
    });

    return parseVariantId(matchedVariant?.id);
  };

  const normalizeLineProperties = (raw) => {
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return undefined;

    const normalized = {};
    Object.entries(raw).forEach(([key, value]) => {
      if (value == null) return;
      normalized[String(key)] = typeof value === 'string' ? value : String(value);
    });

    return Object.keys(normalized).length ? normalized : undefined;
  };

  const resolveVariantId = async (item, payload) => {
    const payloadContext = payload?.context && typeof payload.context === 'object' ? payload.context : null;
    const optionSelections = buildOptionSelections(item, payload, payloadContext);
    const isConfiguratorCheckout = isConfiguratorCheckoutPayload(item, payload, payloadContext);

    const directId = parseVariantId(
      item?.id ??
        item?.variantId ??
        item?.variant_id ??
        item?.merchandiseId ??
        item?.merchandise_id ??
        item?.shopifyVariantId ??
        item?.shopify_variant_id ??
        payload?.variantId ??
        payload?.variant_id ??
        payload?.shopifyVariantId ??
        payload?.shopify_variant_id ??
        payloadContext?.variantId ??
        payloadContext?.variant_id ??
        payloadContext?.shopifyVariantId ??
        payloadContext?.shopify_variant_id
    );
    if (directId) {
      pushDebug('variant_lookup_direct_id', {
        resolvedVariantId: directId,
        isConfiguratorCheckout,
      });
      return directId;
    }

    const mappedProductKeys = [
      item?.productId,
      item?.product_id,
      item?.productSlug,
      item?.product_slug,
      payload?.productId,
      payload?.product_id,
      payload?.selectedProductId,
      payload?.selected_product_id,
      payloadContext?.productId,
      payloadContext?.product_id,
      payloadContext?.selectedProductId,
      payloadContext?.selected_product_id,
    ]
      .filter(Boolean)
      .map((value) => String(value));

    for (const productKey of mappedProductKeys) {
      const mappedVariantId = parseVariantId(CONFIGURATOR_VARIANT_MAP[productKey]);
      if (mappedVariantId) {
        pushDebug('variant_lookup_by_map', {
          productKey,
          resolvedVariantId: mappedVariantId,
        });
        return mappedVariantId;
      }
    }

    const rawHandleCandidates = [
      item?.productHandle,
      item?.product_handle,
      item?.productSlug,
      item?.product_slug,
      item?.handle,
      payload?.productHandle,
      payload?.product_handle,
      payload?.productSlug,
      payload?.product_slug,
      payload?.selectedProductId,
      payloadContext?.productHandle,
      payloadContext?.product_handle,
      payloadContext?.productSlug,
      payloadContext?.product_slug,
      payloadContext?.selectedProductId,
    ].filter(Boolean);

    const directHandleCandidates = isConfiguratorCheckout
      ? rawHandleCandidates
          .flatMap((candidate) => {
            const handle = toHandleCandidate(candidate);
            const prefixedHandle = configuratorHandleFor(candidate);

            if (!handle) return prefixedHandle ? [prefixedHandle] : [];
            if (handle.startsWith(CONFIGURATOR_HANDLE_PREFIX) || handle === 'custom-configurator-order') {
              return [handle];
            }

            return prefixedHandle ? [prefixedHandle] : [];
          })
          .filter(Boolean)
      : rawHandleCandidates;

    for (const handleCandidate of [...new Set(directHandleCandidates)]) {
      const product = await fetchProductByHandle(handleCandidate);
      const resolvedFromOptions = resolveVariantFromProductOptions(product, optionSelections);
      if (resolvedFromOptions) {
        pushDebug('variant_lookup_by_handle_options', {
          handle: handleCandidate,
          optionSelections,
          resolvedVariantId: resolvedFromOptions,
        });
        return resolvedFromOptions;
      }

      const resolvedFromHandle = firstAvailableVariantId(product);
      if (resolvedFromHandle) {
        pushDebug('variant_lookup_by_handle', {
          handle: handleCandidate,
          resolvedVariantId: resolvedFromHandle,
        });
        return resolvedFromHandle;
      }
    }

    const titleCandidates = [
      item?.productTitle,
      item?.shopifyProductTitle,
      item?.title,
      payload?.productTitle,
      payload?.selectedProductTitle,
      payload?.shopifyProductTitle,
      payloadContext?.productTitle,
      payloadContext?.selectedProductTitle,
      payloadContext?.shopifyProductTitle,
    ].filter(Boolean);

    for (const titleCandidate of titleCandidates) {
      const resolvedFromTitle = await resolveVariantByTitle(titleCandidate);
      if (resolvedFromTitle) {
        pushDebug('variant_lookup_by_title', {
          title: titleCandidate,
          resolvedVariantId: resolvedFromTitle,
        });
        return resolvedFromTitle;
      }
    }

    return null;
  };

  const getFirstArray = (source, keys) => {
    for (const key of keys) {
      if (Array.isArray(source?.[key])) return source[key];
    }
    return [];
  };

  const getEventType = (data) => {
    const rawType =
      data?.type ||
      data?.event ||
      data?.action ||
      data?.name ||
      data?.kind ||
      data?.messageType ||
      '';

    return String(rawType).trim().toLowerCase();
  };

  const shouldHandleAsCheckout = (eventType, payload) => {
    if (CHECKOUT_EVENT_TYPES.has(eventType)) return true;
    if (/checkout|buy\s*now|complete\s*order/.test(eventType)) return true;

    if (payload?.checkout === true || payload?.goToCheckout === true || payload?.redirectToCheckout === true) {
      return true;
    }

    return false;
  };

  const shouldHandleAsAddToCart = (eventType) => {
    if (ADD_TO_CART_EVENT_TYPES.has(eventType)) return true;
    return /add[_\s-]*to[_\s-]*cart|cart[_\s-]*add/.test(eventType);
  };

  const normalizeItems = async (items, payload) => {
    if (!Array.isArray(items)) return [];

    const normalizedItems = await Promise.all(
      items.map(async (item) => {
        const id = await resolveVariantId(item, payload);
        const quantity = Math.max(1, parseInteger(item?.quantity ?? item?.qty ?? item?.count) || 1);

        if (!id) return null;

        const normalized = { id, quantity };

        const properties = normalizeLineProperties(
          item?.properties ?? item?.lineItemProperties ?? item?.attributes ?? item?.customProperties ?? null
        );

        if (properties) {
          normalized.properties = properties;
        }

        if (item?.selling_plan || item?.sellingPlan) {
          normalized.selling_plan = item.selling_plan || item.sellingPlan;
        }

        return normalized;
      })
    );

    return normalizedItems.filter(Boolean);
  };

  const postReady = () => {
    if (!iframe.contentWindow) return;

    pushDebug('post_ready_sent', {
      iframeOrigin,
    });

    iframe.contentWindow.postMessage(
      {
        type: 'besu:shopify-ready',
        payload: {
          shopOrigin: window.location.origin,
          shopDomain: window.location.hostname,
          checkoutUrl: CHECKOUT_URL,
          cartAddUrl: '/cart/add.js',
          cartClearUrl: '/cart/clear.js',
        },
      },
      iframeOrigin
    );
  };

  const sendCheckoutError = (message) => {
    if (!iframe.contentWindow) return;

    pushDebug('checkout_error_sent', {
      message,
    });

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
    const originAllowed = allowedOrigins.has(event.origin);

    let data = event.data;
    const receivedAsString = typeof data === 'string';

    pushDebug('message_received', {
      origin: event.origin,
      originAllowed,
      receivedAsString,
      rawDataType: typeof event.data,
      rawDataShape: getPayloadShape(event.data),
    });

    if (!originAllowed) return;

    if (typeof data === 'string') {
      try {
        data = JSON.parse(data);
        pushDebug('message_parsed_json', {
          origin: event.origin,
          parsedShape: getPayloadShape(data),
        });
      } catch (error) {
        pushDebug('message_parse_failed', {
          origin: event.origin,
          parseError: String(error),
        });
        return;
      }
    }

    if (!data || typeof data !== 'object') {
      pushDebug('message_ignored_non_object', {
        origin: event.origin,
        dataType: typeof data,
      });
      return;
    }

    const payload = data.payload && typeof data.payload === 'object' ? data.payload : data;
    const eventType = getEventType(data);
    const isCheckoutEvent = shouldHandleAsCheckout(eventType, payload);
    const isAddToCartEvent = shouldHandleAsAddToCart(eventType);

    pushDebug('message_classified', {
      origin: event.origin,
      eventType,
      isCheckoutEvent,
      isAddToCartEvent,
      dataShape: getPayloadShape(data),
      payloadShape: getPayloadShape(payload),
    });

    if (!isCheckoutEvent && !isAddToCartEvent) {
      pushDebug('message_ignored_unknown_event', {
        eventType,
      });
      return;
    }

    if (isProcessingCheckout) {
      pushDebug('message_ignored_busy', {
        eventType,
      });
      return;
    }

    const payloadItems = getFirstArray(payload, ['items', 'lineItems', 'line_items', 'cartItems', 'cart_items']);
    const dataItems = getFirstArray(data, ['items', 'lineItems', 'line_items', 'cartItems', 'cart_items']);
    const rawItems = payloadItems.length ? payloadItems : dataItems;

    const items = await normalizeItems(rawItems, payload);

    pushDebug('items_normalized', {
      eventType,
      rawItemsLength: Array.isArray(rawItems) ? rawItems.length : 0,
      normalizedItemsLength: items.length,
      firstNormalizedItem: items[0] || null,
    });

    if (!items.length) {
      sendCheckoutError(
        'No valid Shopify variant mapping found for this configuration. Add a variant mapping in configurator-bridge.js.'
      );
      return;
    }

    isProcessingCheckout = true;

    try {
      // Ensure checkout starts from a clean configurator cart state unless explicitly disabled.
      if (payload.replaceCart !== false) {
        pushDebug('cart_clear_start', {
          eventType,
        });
        await fetch('/cart/clear.js', {
          method: 'POST',
          headers: { Accept: 'application/json' },
        });
        pushDebug('cart_clear_done', {
          eventType,
        });
      }

      pushDebug('cart_add_start', {
        eventType,
        itemsLength: items.length,
      });
      const addResponse = await fetch('/cart/add.js', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
        },
        body: JSON.stringify({ items }),
      });

      pushDebug('cart_add_result', {
        eventType,
        ok: addResponse.ok,
        status: addResponse.status,
      });

      if (!addResponse.ok) {
        const errorPayload = await addResponse.json().catch(() => null);
        pushDebug('cart_add_error_payload', {
          eventType,
          errorPayload,
        });
        throw new Error(errorPayload?.description || errorPayload?.message || 'Failed to add configurator items to cart.');
      }

      if (payload.note && typeof payload.note === 'string') {
        pushDebug('cart_note_start', {
          eventType,
          noteLength: payload.note.length,
        });
        await fetch('/cart/update.js', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Accept: 'application/json',
          },
          body: JSON.stringify({ note: payload.note }),
        });
        pushDebug('cart_note_done', {
          eventType,
        });
      }

      if (isCheckoutEvent) {
        pushDebug('checkout_redirect', {
          eventType,
          target: CHECKOUT_URL,
        });
        window.location.href = CHECKOUT_URL;
      }
    } catch (error) {
      console.error('Configurator checkout bridge error:', error);
      pushDebug('bridge_error', {
        eventType,
        error: String(error),
      });
      sendCheckoutError('Unable to start checkout. Please try again.');
      isProcessingCheckout = false;
      return;
    }

    pushDebug('bridge_done', {
      eventType,
      isCheckoutEvent,
    });
    isProcessingCheckout = false;
  });
})();
