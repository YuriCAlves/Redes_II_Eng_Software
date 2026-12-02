"""Parte 2 - iniciar/parar/reiniciar serviços. Consulta: qualquer perfil.
Ação: operador ou admin (seção 7: o leitor só observa). A recusa ao leitor
também vai para a auditoria como "negado"."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .. import audit, config, service_control as sc
from ..deps import current_user, post_only_guard, raise_service_error, require_role
from ..errors import ServiceError

router = APIRouter(prefix="/api/services", tags=["services"])

post_only_guard(router, "/control", "operador")


class ControlBody(BaseModel):
    service: str
    action: str


@router.get("/catalog", dependencies=[Depends(require_role("leitor"))])
def catalog():
    return sc.catalog()


@router.post("/control")
def control(body: ControlBody, user: dict = Depends(current_user)):
    if config.ROLES.index(user["role"]) < config.ROLES.index("operador"):
        audit.record(user=user, resource="services", action=f"service.{body.action}"[:40], result="negado",
                     detail=f"{body.service[:40]}: perfil {user['role']} não pode controlar serviços")
        raise HTTPException(status_code=403, detail="Permissão insuficiente")
    try:
        return sc.control(user, body.service, body.action)
    except ServiceError as exc:
        raise_service_error(exc)
