from odoo import _, api, fields, models
from odoo.exceptions import UserError

QUICK_PRODUCTION_GROUP = 'quick_production.group_quick_production'


class ResUsers(models.Model):
    _inherit = 'res.users'

    quick_production_enabled = fields.Boolean(
        string='Quick Production Active',
        default=False,
        help='Enable the Quick Production app for this user.',
    )
    production_category_ids = fields.Many2many(
        'product.category',
        'res_users_quick_prod_categ_rel',
        'user_id',
        'categ_id',
        string='Production Category',
        help='Products in these categories (and their child categories) are available in Quick Production.',
    )
    production_product_ids = fields.Many2many(
        'product.product',
        'res_users_quick_production_product_rel',
        'user_id',
        'product_id',
        string='Selected Products',
        help='These products are available in Quick Production in addition to the selected categories.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        users = super().create(vals_list)
        users._sync_quick_production_group()
        return users

    def write(self, vals):
        res = super().write(vals)
        if 'quick_production_enabled' in vals:
            self._sync_quick_production_group()
        return res

    def _sync_quick_production_group(self):
        """Keep the Quick Production group in sync with the enabled checkbox.

        The group only controls the visibility of the Quick Production menus.
        """
        group = self.env.ref(QUICK_PRODUCTION_GROUP, raise_if_not_found=False)
        if not group:
            return
        enabled = self.filtered('quick_production_enabled')
        disabled = self - enabled
        if enabled:
            enabled.sudo().write({'group_ids': [fields.Command.link(group.id)]})
        if disabled:
            disabled.sudo().write({'group_ids': [fields.Command.unlink(group.id)]})

    @api.model
    def _get_allowed_production_category_ids(self):
        """Kept for backwards compatibility: the user's allowed category IDs."""
        return self.production_category_ids.ids

    def _check_quick_production_enabled(self):
        """Raise a clear error when Quick Production is disabled for this user."""
        self.ensure_one()
        if not self.quick_production_enabled:
            raise UserError(_(
                'Quick Production is not enabled for your user. '
                'Please ask an administrator to enable it in '
                'Settings > Users & Companies > Users > Quick Production.'
            ))

    def _get_allowed_product_domain(self):
        """Domain of product.product records available to this user."""
        self.ensure_one()
        user = self.sudo()
        categ_ids = user.production_category_ids.ids
        product_ids = user.production_product_ids.ids
        if categ_ids and product_ids:
            return ['|', ('categ_id', 'child_of', categ_ids), ('id', 'in', product_ids)]
        if categ_ids:
            return [('categ_id', 'child_of', categ_ids)]
        if product_ids:
            return [('id', 'in', product_ids)]
        return [('id', '=', False)]

    def _get_allowed_mo_domain(self):
        """Domain of mrp.production records available to this user."""
        self.ensure_one()
        user = self.sudo()
        categ_ids = user.production_category_ids.ids
        product_ids = user.production_product_ids.ids
        if categ_ids and product_ids:
            return [
                '|',
                ('product_id.categ_id', 'child_of', categ_ids),
                ('product_id', 'in', product_ids),
            ]
        if categ_ids:
            return [('product_id.categ_id', 'child_of', categ_ids)]
        if product_ids:
            return [('product_id', 'in', product_ids)]
        return [('id', '=', False)]
