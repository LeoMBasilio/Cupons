from apscheduler.schedulers.background import BackgroundScheduler
from database import db

_scheduler = None


def _verificar_pendentes():
    rows = db.get_solicitacoes_para_auto_pendente()
    for row in rows:
        db.marcar_pendente(row['id'])


def iniciar():
    global _scheduler
    if _scheduler is not None:
        return
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(_verificar_pendentes, 'interval', hours=1, id='auto_pendente')
    _scheduler.start()


def parar():
    global _scheduler
    if _scheduler:
        _scheduler.shutdown(wait=False)
        _scheduler = None
