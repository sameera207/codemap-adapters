# No __init__.py in this folder: Python loads it as a namespace package.
import shop
from .format import money


def totals():
    return money(shop)
