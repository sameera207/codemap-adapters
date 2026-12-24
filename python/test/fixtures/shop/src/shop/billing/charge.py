import importlib
import os.path, stripe
from typing import TYPE_CHECKING, overload

from . import gateway

if TYPE_CHECKING:
    from shop.orders.models import Order
else:
    from shop import orders


@overload
def charge(order: "Order", amount: int) -> str: ...
def charge(order, amount, /, currency="usd", *notes, key, retries=3, **options):
    from shop.orders import models
    return importlib.import_module("shop.reports.daily"), models


class Charge(gateway.Gateway):
    def __init__(self, order, amount=0):
        self.order = order

    @classmethod
    def build(cls, order): ...

    @staticmethod
    def currencies(region): ...

    async def call(self, *, key): ...

    def _retry(self, times): ...
