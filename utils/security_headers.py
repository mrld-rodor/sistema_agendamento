"""
Security headers HTTP aplicados em todas as respostas.

Complementa as mitigações em código (C1 XSS via escapeHtml, C5 JWT expiry,
C6/C7 secret+debug) com defesa em profundidade no nível de protocolo.

Headers always:
  - X-Content-Type-Options: nosniff
  - X-Frame-Options: DENY
  - Referrer-Policy: strict-origin-when-cross-origin
  - Permissions-Policy: camera=(), microphone=(), geolocation=()
  - Content-Security-Policy

Header só em HTTPS:
  - Strict-Transport-Security (HSTS)

CSP + Tailwind CDN:
  cdn.tailwindcss.com é um script que injeta <style> em runtime no <head>.
  Por isso style-src precisa de 'unsafe-inline' (para o <style> injetado),
  mesmo que não haja <style> inline nos templates.

CSP + onclick inline:
  O frontend gera HTML com <button onclick="..."> via innerHTML. CSP sem
  'unsafe-inline' bloqueia esses onclick. Como o refactor para addEventListener
  é escopo separado (C8c), o CSP mantém 'unsafe-inline' como interim.

  Mitigação real hoje: escapeHtml() (C1) escapa dados do servidor e impede
  injeção via onclick. CSP fecha vetores externos (scripts de origens
  não-confiáveis, javascript: URLs, data: URLs, eval implícito).

Uso em app.py:
    from utils.security_headers import register_security_headers
    register_security_headers(app)
"""
from flask import request


CSP = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://cdn.tailwindcss.com; "
    "style-src 'self' 'unsafe-inline' https://cdn.tailwindcss.com; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)


def register_security_headers(app):
    """Registra @app.after_request que adiciona headers de segurança."""

    @app.after_request
    def _add_security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Permissions-Policy'] = (
            'camera=(), microphone=(), geolocation=()'
        )
        response.headers['Content-Security-Policy'] = CSP
        if request.is_secure:
            response.headers['Strict-Transport-Security'] = (
                'max-age=31536000; includeSubDomains'
            )
        return response