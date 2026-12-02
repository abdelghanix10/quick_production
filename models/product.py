from odoo import _, models
from odoo.exceptions import UserError
from odoo.fields import Domain


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def action_open_quick_production_wizard(self):
        """Opens the Quick Production Wizard for this product."""
        self.ensure_one()
        user = self.env.user
        user._check_quick_production_enabled()
        allowed = self.env['product.product'].search_count(
            Domain.AND([
                [('id', '=', self.id)],
                user._get_allowed_product_domain(),
            ])
        )
        if not allowed:
            raise UserError(_(
                'This product is not available for Quick Production. '
                'Please ask an administrator to assign it to your user '
                'or to one of your Production Categories.'
            ))
        return {
            'name': _('Register Production: %s', self.display_name),
            'type': 'ir.actions.act_window',
            'res_model': 'quick.production.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_product_id': self.id},
        }
