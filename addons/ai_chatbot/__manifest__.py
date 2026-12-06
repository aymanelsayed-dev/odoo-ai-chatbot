{
    "name": "AI Chatbot",
    "version": "17.0.1.0.0",
    "summary": "Simple chatbot inside Odoo powered by Claude API",
    "category": "Productivity",
    "depends": ["base"],
    "data": [
        "security/ir.model.access.csv",
        "security/rules.xml",
        "views/chatbot_views.xml",
    ],
    "application": True,
    "installable": True,
    "license": "LGPL-3",
}
