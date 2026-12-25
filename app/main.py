from datetime import datetime
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as HTTPError

from app.db import History, Order, get_db
from app.schemas import (
    ActionData, Health, HistoryOut, OrderCreate, OrderList, OrderOut
)
from app.states import check, states

app = FastAPI(title="Доставка еды")
path = "/api/v1/orders"


def error(code, detail):
    names = {403: "forbidden", 404: "not_found", 409: "invalid_state",
             422: "invalid_data", 503: "db_unavailable"}
    return JSONResponse(
        {"error": names.get(code, "http_error"), "detail": detail},
        status_code=code
    )


@app.exception_handler(HTTPError)
async def http_error(request, exc):
    return error(exc.status_code, exc.detail)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    item = exc.errors()[0]
    return error(422, f"{item['loc'][-1]}: {item['msg']}")


@app.exception_handler(SQLAlchemyError)
async def db_error(request, exc):
    return error(503, "База данных недоступна")


def find_order(db, id, lock=False):
    order = db.get(Order, id, with_for_update=lock)
    if not order:
        raise HTTPException(404, "Заказ не найден")
    return order


@app.post(path, status_code=201, response_model=OrderOut)
def create_order(data: OrderCreate, db=Depends(get_db),
                 x_role: str = Header(pattern=r"\S"),
                 x_actor: str = Header(pattern=r"\S")):
    if x_role != "client":
        raise HTTPException(403, "Заказ создаёт клиент")
    with db.begin():
        number = "ORD-" + uuid4().hex[:12].upper()
        order = Order(number=number, **data.model_dump())
        db.add(order)
        db.flush()
        db.add(History(
            order_id=order.id, action="create", from_status=None,
            to_status=order.status, actor_role=x_role, actor=x_actor
        ))
    return order


@app.get(path + "/{id}", response_model=OrderOut)
def get_order(id: UUID, db=Depends(get_db)):
    return find_order(db, id)


@app.get(path, response_model=OrderList)
def list_orders(status: list[str] = Query(default=[]),
                created_from: datetime | None = None,
                created_to: datetime | None = None,
                restaurant: str | None = None,
                limit: int = Query(20, ge=1, le=100),
                offset: int = Query(0, ge=0), db=Depends(get_db)):
    query = db.query(Order)
    if status:
        check(set(status) <= states.keys(), "Неизвестный статус")
        query = query.filter(Order.status.in_(status))
    if created_from:
        query = query.filter(Order.created_at >= created_from)
    if created_to:
        query = query.filter(Order.created_at <= created_to)
    if restaurant:
        query = query.filter(Order.restaurant == restaurant)
    total = query.count()
    rows = query.order_by(Order.created_at.desc(), Order.id)
    return {"items": rows.offset(offset).limit(limit).all(),
            "total": total}


@app.get(path + "/{id}/actions", response_model=list[str])
def get_actions(id: UUID, x_role: str = Header(pattern=r"\S"),
                db=Depends(get_db)):
    order = find_order(db, id)
    state = states[order.status]()
    return [a for a, role in state.actions.items() if role == x_role]


@app.post(path + "/{id}/actions/{action}", response_model=OrderOut)
def do_action(id: UUID, action: str, data: ActionData,
              x_role: str = Header(pattern=r"\S"),
              x_actor: str = Header(pattern=r"\S"), db=Depends(get_db)):
    with db.begin():
        order = find_order(db, id, lock=True)
        old = order.status
        state = states[old]()
        state.execute(order, action, x_role, data)
        db.add(History(
            order_id=id, action=action, from_status=old,
            to_status=order.status, actor_role=x_role,
            actor=x_actor, comment=data.comment
        ))
    return order


@app.get(path + "/{id}/history", response_model=list[HistoryOut])
def get_history(id: UUID, db=Depends(get_db)):
    find_order(db, id)
    query = select(History).where(History.order_id == id)
    return db.scalars(query.order_by(History.id)).all()


@app.get("/health", response_model=Health)
def health(db=Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "db": "ok"}
