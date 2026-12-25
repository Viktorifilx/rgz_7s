from fastapi import HTTPException


def check(condition, message):
    if not condition:
        raise HTTPException(422, message)


class State:
    actions = {}

    def execute(self, order, action, role, data):
        if action not in self.actions:
            raise HTTPException(409, "Действие недоступно")
        if self.actions[action] != role:
            raise HTTPException(403, "Недостаточно прав")

        fields = {"submit": "house", "check_food": "food_ok",
                  "check_zone": "zone_ok"}
        for field in data.model_fields_set - {"comment"}:
            check(field == fields.get(action), "Недопустимое поле")

        if action == "expire":
            order.status = "expired"
        else:
            self.apply(order, action, data)


class Draft(State):
    actions = {"submit": "client", "expire": "system"}

    def apply(self, order, action, data):
        if data.house is not None:
            order.house = data.house
        order.status = "review"


class Review(State):
    actions = {"revise": "support", "approve": "support",
               "expire": "system"}

    def apply(self, order, action, data):
        if action == "revise":
            check(not order.house, "Номер дома уже указан")
            order.status = "draft"
        else:
            check(order.house, "Не указан номер дома")
            order.status = "checking"


class Checking(State):
    actions = {"check_food": "restaurant", "check_zone": "courier",
               "confirm": "system", "reject": "system"}

    def apply(self, order, action, data):
        if action == "check_food":
            check(order.food_ok is None, "Блюдо уже проверено")
            check(data.food_ok is not None, "Укажите food_ok")
            order.food_ok = data.food_ok
        elif action == "check_zone":
            check(order.zone_ok is None, "Адрес уже проверен")
            check(data.zone_ok is not None, "Укажите zone_ok")
            order.zone_ok = data.zone_ok
        else:
            check(None not in (order.food_ok, order.zone_ok),
                  "Дождитесь обеих проверок")
            if action == "confirm":
                check(order.food_ok and order.zone_ok,
                      "Заказ выполнить нельзя")
                order.status = "cooking"
            else:
                check(not (order.food_ok and order.zone_ok),
                      "Обе проверки пройдены")
                order.status = "rejected"


class Cooking(State):
    actions = {"finish": "restaurant"}

    def apply(self, order, action, data):
        order.status = "ready"


class Ready(State):
    actions = {"pick_up": "courier"}

    def apply(self, order, action, data):
        order.status = "delivery"


class Delivery(State):
    actions = {"deliver": "courier"}

    def apply(self, order, action, data):
        order.status = "delivered"


class Delivered(State):
    pass


class Rejected(State):
    pass


class Expired(State):
    pass


states = {
    "draft": Draft, "review": Review, "checking": Checking,
    "cooking": Cooking, "ready": Ready, "delivery": Delivery,
    "delivered": Delivered, "rejected": Rejected, "expired": Expired
}
