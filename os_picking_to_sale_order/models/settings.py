from odoo import fields, models

AUTO_SO_MODES = [
    ('draft', 'Quotation (draft)'),
    ('confirm', 'Confirmed Sales Order'),
    ('invoice', 'Confirmed Sales Order + draft Invoice'),
]


class ResCompany(models.Model):
    _inherit = 'res.company'

    auto_so_mode = fields.Selection(AUTO_SO_MODES, string='Auto Sales Order result', default='draft', required=True)
    auto_so_picking_type_ids = fields.Many2many(
        'stock.picking.type', 'res_company_auto_so_picking_type_rel', 'company_id', 'picking_type_id',
        string='Auto Sales Order operation types',
        help='Only deliveries of these operation types create a Sales Order. Leave empty for all delivery types.')


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    auto_so_mode = fields.Selection(related='company_id.auto_so_mode', readonly=False)
    auto_so_picking_type_ids = fields.Many2many(related='company_id.auto_so_picking_type_ids', readonly=False)


class ResPartner(models.Model):
    _inherit = 'res.partner'

    no_auto_sale_order = fields.Boolean(
        string='No auto Sales Order',
        help='Deliveries to this customer never create a Sales Order automatically.')
