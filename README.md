# Odoo Auto Sales Order from Delivery (Delivery Order to Sales Order)

![Odoo create Sales Order from Delivery Order](os_picking_to_sale_order/static/description/banner.png)

Create a **Sales Order automatically from a validated Delivery Order** in Odoo. When you ship goods without a Sales Order (direct delivery, picking created by hand, stock sent first and billed later), this module creates the Sales Order for you, with the customer's pricelist and taxes, linked to the delivery and ready to invoice.

**Odoo 19.0** · Community and Enterprise · by [Technoverse Systems](https://technoversesystems.com)

👉 **Demo video, screenshots and price: https://technoversesystems.com/odoo-auto-sales-order-from-delivery**

## Features
- Sales Order created automatically when a delivery (picking) is validated
- Customer pricelist, taxes and fiscal position applied
- Delivered quantities linked to order lines, so you can create the invoice from the delivery right away
- Choose the result: quotation, confirmed Sales Order, or confirmed Sales Order + draft invoice
- Confirming the order does not create a second delivery
- Returns lower the order quantity and create a draft credit note when already invoiced
- Wizard: create Sales Orders for past deliveries in bulk, one per customer or one per delivery
- Limit to chosen delivery operation types, switch off per customer
- Warehouse, salesperson, sales team and multi-company handled
- "Auto SO" ribbon, smart button, search filter and chatter log

## Screenshots
| | |
|---|---|
| ![Sales Order created from delivery](os_picking_to_sale_order/static/description/01_delivery_auto_so.jpg) | ![Sales Order with pricelist and taxes](os_picking_to_sale_order/static/description/02_sales_order.jpg) |
| ![Return creates credit note](os_picking_to_sale_order/static/description/03_return_credit_note.jpg) | ![Create Sales Orders for past deliveries](os_picking_to_sale_order/static/description/05_wizard_past_deliveries.jpg) |

## Install
1. Copy `os_picking_to_sale_order` into your Odoo addons path.
2. Update the Apps list and install **Auto Sales Order from Delivery**.
3. Settings → Inventory → *Auto Sales Order from Delivery* to choose the result.

Branches: `14.0` `15.0` `16.0` `17.0` `18.0` `19.0` `20.0`

## Support
Licensed OPL-1. Buy, get installation help or ask for a customisation: [technoversesystems.com](https://technoversesystems.com/odoo-auto-sales-order-from-delivery) · support@technoversesystems.com
