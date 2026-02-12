import random
from dataclasses import dataclass

from enum import Enum
from typing import List

from game.message_bus import EventBus


class Colors(Enum):
    GREEN = 1
    BLUE = 2
    RED = 3
    YELLOW = 4


class BackColors(Enum):
    GREEN = 1
    BLUE = 2
    RED = 3
    YELLOW = 4
    GOLD = 5


@dataclass()
class Card:
    color: Colors
    back_color: Colors
    number: int

    def with_frame(self):
        str = f"|  {self.number:2}  |"

        return str

    def is_next_card(self, target_card: "Card") -> bool:
        return self.color == target_card.color and self.number == target_card.number + 1

    def __repr__(self):
        return self.with_frame()

    def __dict__(self):
        return {
            "number": self.number,
            "color": self.color.name.lower(),
            "backColor": self.back_color.name.lower(),
        }


class DecOfCards:
    stack_pool = List[List[Card]]

    def __init__(self):
        self.stack_pool = []
        for back_color in list(BackColors):
            self.stack_pool.append(self.create_a_dec(back_color))

    def create_a_dec(self, back_color):
        cards = []
        numbers = range(1, 11)
        for color in list(Colors):
            for number in numbers:
                cards.append(Card(number=number, color=color, back_color=back_color))

        random.shuffle(cards)

        return cards


class CardStack:
    name: str
    message_bus: EventBus

    def __init__(self, name, message_bus, *args):
        self.name = name
        self.elements = list(args)
        self.message_bus = message_bus

    def append(self, element):
        text = f"appended element to {self.name}"
        print(text)
        self.message_bus.publish("all", text)
        self.elements.append(element)

    def pop(self, index=-1):
        text = f"poped element from {self.name}"
        self.message_bus.publish("all", text)
        return self.elements.pop(index)

    def __getitem__(self, index):
        return self.elements[index]

    def __setitem__(self, index, value):
        self.elements[index] = value

    def __len__(self):
        return len(self.elements)

    def __repr__(self):
        return repr(self.elements)

    def concatenate(self, other_list):
        # Check if the other_list is an instance of CustomList
        if isinstance(other_list, CardStack):
            # Concatenate the items of both lists
            concatenated_items = self.elements + other_list.elements
            # Return a new instance of CustomList with the concatenated items
            return CardStack(concatenated_items)
        else:
            raise TypeError("Can only concatenate with another CustomList")


class GamesCardStack(CardStack):
    pass
