clientes_pedido = {}     
historico = {}          
clientes_promocao = []   
loop = None
 
def _entregar_pedido(id_pedido, msg):
    historico.setdefault(id_pedido, []).append(msg)
    for fila in list(clientes_pedido.get(id_pedido, [])):
        fila.put_nowait(msg)
 
def notificar(id_pedido, msg):
    if loop is None:
        historico.setdefault(id_pedido, []).append(msg)
        return
    loop.call_soon_threadsafe(_entregar_pedido, id_pedido, msg)
 
def _entregar_promocao(promo):
    emails = {e.strip().lower() for e in promo.get("emails", [])}
    for email, fila in list(clientes_promocao):
        if email in emails:
            fila.put_nowait(promo)
 
def notificar_promocao(promo):
    if loop is None:
        return
    loop.call_soon_threadsafe(_entregar_promocao, promo)