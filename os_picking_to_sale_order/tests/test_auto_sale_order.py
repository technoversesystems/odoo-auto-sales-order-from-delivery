from odoo.tests.common import SavepointCase as TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestAutoSaleOrder(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['res.config.settings'].create({'group_product_pricelist': True}).execute()
        cls.product = cls.env['product.product'].create({
            'name': 'Auto SO Widget', 'type': 'product', 'list_price': 100.0})
        cls.pricelist = cls.env['product.pricelist'].create({
            'name': 'Auto SO 10% off',
            'item_ids': [(0, 0, {'compute_price': 'percentage', 'percent_price': 10,
                                 'applied_on': '0_product_variant', 'product_id': cls.product.id})],
        })
        cls.partner = cls.env['res.partner'].create({
            'name': 'Auto SO Customer', 'property_product_pricelist': cls.pricelist.id})
        cls.wh = cls.env['stock.warehouse'].search([('company_id', '=', cls.env.company.id)], limit=1)
        cls.customers = cls.env.ref('stock.stock_location_customers')
        cls.env['stock.quant']._update_available_quantity(cls.product, cls.wh.lot_stock_id, 10)

    def _delivery(self, partner, qty=3):
        picking = self.env['stock.picking'].create({
            'partner_id': partner.id if partner else False,
            'picking_type_id': self.wh.out_type_id.id,
            'location_id': self.wh.lot_stock_id.id,
            'location_dest_id': self.customers.id,
            'move_lines': [(0, 0, {'name': 'Auto SO test', 'product_id': self.product.id, 'product_uom_qty': qty,
                                 'product_uom': self.product.uom_id.id,
                                 'location_id': self.wh.lot_stock_id.id,
                                 'location_dest_id': self.customers.id})],
        })
        picking.action_confirm()
        picking.action_assign()
        picking.move_lines.quantity_done = qty
        picking.button_validate()
        return picking

    def test_creates_order_with_pricelist(self):
        picking = self._delivery(self.partner)
        order = picking.sale_id
        self.assertTrue(order and picking.auto_sale_order)
        self.assertEqual(order.partner_id, self.partner)
        self.assertEqual(order.pricelist_id, self.pricelist)
        self.assertEqual(order.order_line.product_uom_qty, 3)
        self.assertAlmostEqual(order.order_line.price_unit, 90.0)
        self.assertEqual(picking.move_lines.sale_line_id, order.order_line)
        self.assertEqual(order.warehouse_id, self.wh)
        self.assertIn('data-oe-model="stock.picking"', ''.join(order.message_ids.mapped('body')))

    def test_confirm_mode_no_second_delivery(self):
        self.env.company.auto_so_mode = 'confirm'
        picking = self._delivery(self.partner)
        order = picking.sale_id
        self.assertEqual(order.state, 'sale')
        self.assertEqual(order.picking_ids, picking)
        self.assertEqual(order.order_line.qty_delivered, 3)

    def test_invoice_mode(self):
        self.env.company.auto_so_mode = 'invoice'
        order = self._delivery(self.partner).sale_id
        self.assertEqual(order.state, 'sale')
        self.assertEqual(len(order.invoice_ids), 1)
        self.assertEqual(order.invoice_ids.state, 'draft')
        self.assertAlmostEqual(order.invoice_ids.amount_untaxed, 270.0)

    def _return(self, picking, qty):
        wiz = self.env['stock.return.picking'].with_context(
            active_id=picking.id, active_model='stock.picking').create({'picking_id': picking.id})
        wiz._onchange_picking_id()
        wiz.product_return_moves.quantity = qty
        ret = self.env['stock.picking'].browse(wiz._create_returns()[0])
        ret.move_lines.quantity_done = qty
        ret.button_validate()
        return ret

    def test_return_draft_lowers_qty(self):
        picking = self._delivery(self.partner)
        self._return(picking, 1)
        self.assertEqual(picking.sale_id.order_line.product_uom_qty, 2)

    def test_return_after_invoice_credit_note(self):
        self.env.company.auto_so_mode = 'invoice'
        picking = self._delivery(self.partner)
        order = picking.sale_id
        order.invoice_ids.action_post()
        self._return(picking, 1)
        self.assertEqual(order.order_line.product_uom_qty, 2)
        self.assertEqual(order.order_line.qty_delivered, 2)
        refund = order.invoice_ids.filtered(lambda i: i.move_type == 'out_refund')
        self.assertEqual(len(refund), 1)
        self.assertAlmostEqual(refund.amount_untaxed, 90.0)
        self.assertEqual(len(order.picking_ids.filtered(lambda p: p.picking_type_id.code == 'outgoing')), 1)

    def test_wizard_groups_past_deliveries(self):
        self.partner.no_auto_sale_order = True  # old deliveries made without auto SO
        p1, p2 = self._delivery(self.partner, 1), self._delivery(self.partner, 2)
        self.assertFalse(p1.sale_id or p2.sale_id)
        wiz = self.env['auto.so.wizard'].with_context(
            active_model='stock.picking', active_ids=(p1 | p2).ids).create({})
        self.assertEqual(wiz.eligible_count, 2)
        wiz.action_create()
        order = p1.sale_id
        self.assertTrue(order and p2.sale_id == order)
        self.assertEqual(sum(order.order_line.mapped('product_uom_qty')), 3)
        self.assertEqual(len(order.order_line), 2)

    def test_wizard_one_order_per_delivery(self):
        self.partner.no_auto_sale_order = True
        p1, p2 = self._delivery(self.partner, 1), self._delivery(self.partner, 2)
        self.env['auto.so.wizard'].create(
            {'picking_ids': [(6, 0, (p1 | p2).ids)], 'group_by_customer': False}).action_create()
        self.assertTrue(p1.sale_id and p2.sale_id and p1.sale_id != p2.sale_id)

    def test_partner_opt_out(self):
        self.partner.no_auto_sale_order = True
        self.assertFalse(self._delivery(self.partner).sale_id)

    def test_operation_type_filter(self):
        other = self.wh.out_type_id.copy({'name': 'Other delivery', 'sequence_code': 'OTH'})
        self.env.company.auto_so_picking_type_ids = other
        self.assertFalse(self._delivery(self.partner).sale_id)
        self.env.company.auto_so_picking_type_ids = self.wh.out_type_id
        self.assertTrue(self._delivery(self.partner).sale_id)

    def test_no_partner_no_order(self):
        picking = self._delivery(False)
        self.assertEqual(picking.state, 'done')
        self.assertFalse(picking.sale_id)
        self.assertFalse(picking.auto_sale_order)
