import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from database import db

MESES = ['', 'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
         'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']


def _formatar_brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')


def montar_tabela_html(cliente: dict, percentual: int, valor_negociado: float) -> str:
    marca = cliente.get('marca', '')
    meta_label = {3: 'meta_3pct', 5: 'meta_5pct_total', 10: 'meta_10pct'}[percentual]
    meta_val = cliente.get(meta_label, 0)

    style_table = (
        "border-collapse:collapse;font-family:Arial,sans-serif;font-size:12px;"
        "width:100%;margin-top:10px;"
    )
    style_th = (
        "background:#1a1a2e;color:#fff;padding:8px 6px;border:1px solid #ccc;"
        "text-align:center;white-space:nowrap;"
    )
    style_td = "padding:6px;border:1px solid #ccc;text-align:center;white-space:nowrap;"

    headers = [
        'Nacional', 'Regional', 'Cód de Rep. SAP', 'Representante', 'Marca',
        'Cód Cliente', 'Razão Social', 'Lista de Preço - SAP', 'Canal', 'Subcanal',
        f'Meta {percentual}%', 'Valor Negociado R$'
    ]
    valores = [
        cliente.get('nacional', ''),
        cliente.get('regional', ''),
        cliente.get('cod_rep_sap', ''),
        cliente.get('representante', ''),
        marca,
        cliente.get('cod_cliente', ''),
        cliente.get('razao_social', ''),
        cliente.get('lista_preco_sap', ''),
        cliente.get('canal', ''),
        cliente.get('subcanal', ''),
        _formatar_brl(meta_val),
        _formatar_brl(valor_negociado),
    ]

    ths = ''.join(f'<th style="{style_th}">{h}</th>' for h in headers)
    tds = ''.join(f'<td style="{style_td}">{v}</td>' for v in valores)

    return f'<table style="{style_table}"><thead><tr>{ths}</tr></thead><tbody><tr>{tds}</tr></tbody></table>'


def montar_tabela_texto(cliente: dict, percentual: int, valor_negociado: float) -> str:
    """Versão texto simples da tabela para fallback."""
    meta_label = {3: 'meta_3pct', 5: 'meta_5pct_total', 10: 'meta_10pct'}[percentual]
    meta_val = cliente.get(meta_label, 0)

    linhas = [
        f"Nacional: {cliente.get('nacional', '')}",
        f"Regional: {cliente.get('regional', '')}",
        f"Cód de Rep. SAP: {cliente.get('cod_rep_sap', '')}",
        f"Representante: {cliente.get('representante', '')}",
        f"Marca: {cliente.get('marca', '')}",
        f"Cód Cliente: {cliente.get('cod_cliente', '')}",
        f"Razão Social: {cliente.get('razao_social', '')}",
        f"Lista de Preço - SAP: {cliente.get('lista_preco_sap', '')}",
        f"Canal: {cliente.get('canal', '')}",
        f"Subcanal: {cliente.get('subcanal', '')}",
        f"Meta {percentual}%: {_formatar_brl(meta_val)}",
        f"Valor Negociado R$: {_formatar_brl(valor_negociado)}",
    ]
    return '\n'.join(linhas)


def montar_preview(cliente: dict, percentual: int, valor_negociado: float) -> str:
    """Retorna HTML completo para preview no formulário."""
    marca = (cliente.get('marca') or '').lower()
    intro = f"preciso de um cupom de {percentual}% de {marca}"
    tabela = montar_tabela_html(cliente, percentual, valor_negociado)
    return f"<p><b>{intro}</b></p>{tabela}"


def enviar_email(cliente: dict, percentual: int, valor_negociado: float) -> str:
    """
    Envia e-mail ao gestor.
    Retorna 'ok' em caso de sucesso ou mensagem de erro.
    """
    config = db.get_config_remetente()
    if not config:
        return "Remetente não configurado. Vá em Configurações → Conta de e-mail."

    email_gestor = db.get_email_gestor(cliente.get('marca', ''), percentual)
    if not email_gestor:
        return (f"E-mail do gestor não configurado para "
                f"{cliente.get('marca', '')} {percentual}%. "
                f"Vá em Configurações → E-mails dos Gestores.")

    marca = (cliente.get('marca') or '').lower()
    assunto = f"Solicitação de cupom {percentual}% - {cliente.get('razao_social', '')} ({marca.upper()})"
    intro_txt = f"preciso de um cupom de {percentual}% de {marca}"
    intro_html = f"<p>{intro_txt}</p>"
    tabela_html = montar_tabela_html(cliente, percentual, valor_negociado)
    tabela_txt = montar_tabela_texto(cliente, percentual, valor_negociado)

    msg = MIMEMultipart('alternative')
    msg['Subject'] = assunto
    msg['From'] = config['email']
    msg['To'] = email_gestor

    parte_txt = MIMEText(f"{intro_txt}\n\n{tabela_txt}", 'plain', 'utf-8')
    parte_html = MIMEText(f"{intro_html}{tabela_html}", 'html', 'utf-8')
    msg.attach(parte_txt)
    msg.attach(parte_html)

    try:
        ctx = ssl.create_default_context()
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, context=ctx) as smtp:
            smtp.login(config['email'], config['app_password'])
            smtp.sendmail(config['email'], email_gestor, msg.as_string())
        return 'ok'
    except smtplib.SMTPAuthenticationError:
        return "Falha de autenticação. Verifique o e-mail e a senha de app."
    except Exception as e:
        return f"Erro ao enviar e-mail: {e}"
