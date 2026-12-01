from odoo import models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    def _action_launch_stock_rule(self, *args, **kwargs):
        # Auto Sales Orders are made from deliveries that are already done:
        # confirming them or lowering a quantity must not create new pickings.
        if self.env.context.get('auto_so_no_procurement'):
            return True
        return super()._action_launch_stock_rule(*args, **kwargs)
