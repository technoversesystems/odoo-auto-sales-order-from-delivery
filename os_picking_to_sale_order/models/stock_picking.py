from markupsafe import Markup

from odoo import _, fields, models


def _link(rec):
    return Markup('<a href="#" data-oe-model="%s" data-oe-id="%s">%s</a>') % (
        rec._name, rec.id, rec.display_name)


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    auto_sale_order = fields.Boolean(
        string='Auto-created Sales Order', readonly=True, copy=False,
        help='The Sales Order of this delivery was created automatically when it was validated.')

    def action_view_sale_order(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Sales Order'),
            'res_model': 'sale.order',
            'res_id': self.sale_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def _auto_so_moves(self):
        return self.move_lines.filtered(lambda m: m.product_id and m.quantity_done)

    def _auto_so_eligible(self, manual=False):
        """Deliveries that should get a Sales Order. The settings filters
        (operation types, customer opt-out) only apply to the automatic run."""
        return self.filtered(
            lambda p: p.state == 'done'
            and p.picking_type_id.code == 'outgoing'
            and not p.sale_id
            and p.partner_id
            and (manual or not p.partner_id.commercial_partner_id.no_auto_sale_order)
            and (manual or not p.company_id.auto_so_picking_type_ids
                 or p.picking_type_id in p.company_id.auto_so_picking_type_ids)
            and p._auto_so_moves()
        )

    def _auto_so_prepare_values(self):
        self.ensure_one()
        partner = self.partner_id.commercial_partner_id
        vals = {
            'partner_id': partner.id,
            'partner_shipping_id': self.partner_id.id,
            'company_id': self.company_id.id,
            'origin': self.name,
            'picking_policy': 'direct',
            'user_id': partner.user_id.id or self.env.user.id,
        }
        if self.picking_type_id.warehouse_id:
            vals['warehouse_id'] = self.picking_type_id.warehouse_id.id
        if 'team_id' in partner._fields and partner.team_id:  # field added by crm
            vals['team_id'] = partner.team_id.id
        return vals

    def _auto_so_prepare_line(self, order, move):
        # price_unit, taxes and discount are left to the sale.order.line
        # computes, so the customer's pricelist and fiscal position apply.
        return {
            'order_id': order.id,
            'product_id': move.product_id.id,
            'product_uom_qty': move.quantity_done,
            'product_uom': move.product_uom.id,
        }

    def _auto_create_sale_orders(self, manual=False, group_by_customer=False):
        """Create Sales Orders for eligible deliveries; returns the orders.
        With group_by_customer, deliveries of the same customer, company and
        warehouse share one order."""
        groups = {}
        for picking in self._auto_so_eligible(manual=manual):
            key = (picking.partner_id.commercial_partner_id.id, picking.company_id.id,
                   picking.picking_type_id.warehouse_id.id) if group_by_customer else picking.id
            groups[key] = groups.get(key, self.browse()) | picking
        orders = self.env['sale.order']
        for pickings in groups.values():
            first = pickings[0].with_company(pickings[0].company_id)
            vals = first._auto_so_prepare_values()
            vals['origin'] = ', '.join(pickings.mapped('name'))
            if len(pickings) > 1:
                vals['partner_shipping_id'] = vals['partner_id']
            order = self.env['sale.order'].with_company(first.company_id).create(vals)
            for picking in pickings:
                for move in picking._auto_so_moves():
                    move.sale_line_id = self.env['sale.order.line'].create(
                        picking._auto_so_prepare_line(order, move))
                picking.message_post(body=Markup(_('Sales Order %s was created automatically from this delivery.'))
                                  % _link(order))
            for picking in pickings:  # sale_id write is singleton-only in sale_stock
                picking.write({'sale_id': order.id, 'auto_sale_order': True})
            first._auto_so_finalize(order)
            order.message_post(body=Markup(_('Created automatically from delivery %s.'))
                               % Markup(', ').join(_link(p) for p in pickings))
            orders |= order
        return orders

    def _auto_so_finalize(self, order):
        """Confirm and/or invoice the order according to the company setting.
        The delivery moves are already linked to the order lines, so confirming
        does not create a second delivery."""
        mode = self.company_id.auto_so_mode
        if mode in ('confirm', 'invoice'):
            order.with_context(auto_so_no_procurement=True).action_confirm()
        if mode == 'invoice':
            order._create_invoices()

    def _auto_so_process_returns(self):
        """A validated return of an auto-created delivery lowers the Sales Order
        quantity; if the order was already invoiced, a draft credit note is made."""
        returns = self.filtered(lambda p: p.state == 'done' and p.picking_type_id.code == 'incoming'
                                and p.move_lines.origin_returned_move_id.picking_id.filtered('auto_sale_order'))
        for picking in returns:
            origin = picking.move_lines.origin_returned_move_id.picking_id.filtered('auto_sale_order')[:1]
            order = origin.sale_id.with_context(auto_so_no_procurement=True)
            for move in picking.move_lines.filtered(lambda m: m.quantity_done):
                line = move.sale_line_id or move.origin_returned_move_id.sale_line_id
                if not line or line.order_id != order:
                    continue
                move.sale_line_id = line
                qty = move.product_uom._compute_quantity(move.quantity_done, line.product_uom)
                line.with_context(auto_so_no_procurement=True).product_uom_qty = max(line.product_uom_qty - qty, 0.0)
            refund = self.env['account.move']
            if order.invoice_ids.filtered(lambda i: i.move_type == 'out_invoice' and i.state != 'cancel'):
                refund = order._create_invoices(final=True)
            msg = Markup(_('Return %s lowered the quantities of this order.')) % _link(picking)
            if refund:
                msg = Markup(_('Return %(ret)s lowered the quantities; credit note %(cn)s was created.')) % {
                    'ret': _link(picking), 'cn': Markup(', ').join(_link(r) for r in refund)}
            order.message_post(body=msg)

    def button_validate(self):
        res = super().button_validate()
        self._auto_create_sale_orders()
        self._auto_so_process_returns()
        return res
