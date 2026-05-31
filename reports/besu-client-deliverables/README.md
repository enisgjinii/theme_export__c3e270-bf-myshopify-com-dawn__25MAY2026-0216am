# Besu Customs — Client PDF Package

Three PDFs for client delivery, generated from live store walkthrough screenshots.

## Generate

```bash
cd reports/besu-client-deliverables
python3 generate_client_pdfs.py
```

Requires: `pip install reportlab pillow`

## Deliverables

| PDF | Contents |
|-----|----------|
| **Besu_Customs_01_Shopify_Store_Guide.pdf** | Homepage, school collections, catalog, products, contact, cart, checkout |
| **Besu_Customs_02_3D_Configurator_Guide.pdf** | All 9 configurator steps + review + submit (screenshots) |
| **Besu_Customs_03_Complete_End_to_End_Flow.pdf** | Full journey, production email files, integration notes, client checklist |

## Live URLs

- Store: https://c3e270-bf.myshopify.com/
- Configurator: https://c3e270-bf.myshopify.com/pages/configurator
- 3D app: https://besu-customs.vercel.app/

Screenshots are symlinked from `besu-site-audit/screenshots` and `besu-configurator-full-walkthrough/screenshots`.
