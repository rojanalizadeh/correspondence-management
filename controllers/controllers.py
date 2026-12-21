# -*- coding: utf-8 -*-
# from odoo import http


# class Correspondence-management(http.Controller):
#     @http.route('/correspondence-management/correspondence-management', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/correspondence-management/correspondence-management/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('correspondence-management.listing', {
#             'root': '/correspondence-management/correspondence-management',
#             'objects': http.request.env['correspondence-management.correspondence-management'].search([]),
#         })

#     @http.route('/correspondence-management/correspondence-management/objects/<model("correspondence-management.correspondence-management"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('correspondence-management.object', {
#             'object': obj
#         })

