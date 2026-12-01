from odoo import _, api, fields, models
from odoo.exceptions import UserError


class AutoSoWizard(models.TransientModel):
    _name = 'auto.so.wizard'
    _description = 'Create Sales Orders from Deliveries'

    picking_ids = fields.Many2many('stock.picking', string='Deliveries')
    eligible_count = fields.Integer(compute='_compute_eligible_count')
    group_by_customer = fields.Boolean(
        'One Sales Order per customer', default=True,
        help='Deliveries of the same customer and warehouse go into one Sales Order.')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if self.env.context.get('active_model') == 'stock.picking':
            res['picking_ids'] = [(6, 0, self.env.context.get('active_ids', []))]
        return res

    @api.depends('picking_ids')
    def _compute_eligible_count(self):
        for wiz in self:
            wiz.eligible_count = len(wiz.picking_ids._auto_so_eligible(manual=True))

    def action_create(self):
        orders = self.picking_ids._auto_create_sale_orders(manual=True, group_by_customer=self.group_by_customer)
        if not orders:
            raise UserError(_('None of the selected deliveries can get a Sales Order. A delivery needs to be '
                              'done, have a customer, have delivered quantities and no Sales Order yet.'))
        action = self.env['ir.actions.act_window']._for_xml_id('sale.action_orders')
        action.update({'domain': [('id', 'in', orders.ids)], 'context': {}})
        if len(orders) == 1:
            action.update({'view_mode': 'form', 'views': [(False, 'form')], 'res_id': orders.id})
        return action
