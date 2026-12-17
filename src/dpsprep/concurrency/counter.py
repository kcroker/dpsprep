__lazy_modules__ = ['collections.abc']

from collections.abc import MutableMapping


class PageCounter:
    total: int
    images: MutableMapping[int, bool]
    text: MutableMapping[int, bool]

    def __init__(
        self,
        total: int,
        image_default: bool = False,
        text_default: bool = False,
    ) -> None:
        self.total = total
        self.images = dict.fromkeys(range(total), image_default)
        self.text = dict.fromkeys(range(total), text_default)
