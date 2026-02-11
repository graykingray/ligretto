import random
from typing import List

from game.card import CardStack, Card, Colors
from game.exception import AlreadyThereException
from game.message_bus import EventBus


class PlayersCards:
    hand: CardStack
    front: CardStack
    ligretto: CardStack
    bin: CardStack
    message_bus: EventBus

    def __init__(self, message_bus: EventBus):
        self.message_bus = message_bus
        self.hand = CardStack(name="hand", message_bus=message_bus)
        self.front = CardStack(name="front", message_bus=message_bus)
        self.ligretto = CardStack(name="ligretto", message_bus=message_bus)
        self.bin = CardStack(name="next", message_bus=message_bus)

    @property
    def ligretto_size(self) -> int:
        return len(self.ligretto)

    def get_player_list(self, player: "Player"):
        players_list = []
        try:
            players_list.append(self.bin[-1])
        except IndexError:
            player.refill()

        players_list.extend(self.front)
        players_list.append(self.ligretto[-1])

        return players_list

    def to_number_list(self, cards: List[Card]):
        return [card.number for card in cards]


class Player:
    cards: PlayersCards
    name: str
    uuid: str
    dec_color: Colors
    front_card_size = 5

    def __init__(self, uuid: str, name: str, message_bus: EventBus, shuffled_cards):
        self.uuid = uuid
        self.name = name
        self.dec_color = shuffled_cards[0].back_color
        cards = PlayersCards(message_bus=message_bus)
        cards.hand = shuffled_cards

        for _ in range(5):
            cards.front.append(cards.hand.pop())

        for _ in range(10):
            cards.ligretto.append(cards.hand.pop())

        self.cards = cards
        self.hand_to_next()

    def refill(self):
        if len(self.cards.hand) == 0:
            self.cards.hand = self.cards.bin[:]
            self.cards.bin = []
            random.shuffle(self.cards.hand)

    def hand_to_next(self):
        self.refill()

        for _ in range(3):
            try:
                self.cards.bin.append(self.cards.hand.pop())
            except IndexError:
                self.refill()

    def search_for_move(self, game):
        self.hand_to_next()

        self.check_for_one_next(cards_to_pop=self.cards.ligretto, game=game)
        self.check_for_one(cards_to_pop=self.cards.front, cards_to_fill=self.cards.hand, game=game)
        self.check_for_one_next(cards_to_pop=self.cards.bin, game=game)

        for stack in game.get_stacks():
            top_card = stack[-1]
            top_value = top_card.number
            next_value = top_value + 1
            try:
                self.check_for_one_next(
                    cards_to_pop=self.cards.ligretto,
                    game=game,
                    number_to_find=next_value,
                    color=top_card.color,
                    stack_to_append=stack,
                )
                self.check_for_one(
                    cards_to_pop=self.cards.front,
                    cards_to_fill=self.cards.hand,
                    game=game,
                    number_to_find=next_value,
                    color=top_card.color,
                    stack_to_append=stack,
                )
                self.check_for_one_next(
                    cards_to_pop=self.cards.bin,
                    game=game,
                    number_to_find=next_value,
                    color=top_card.color,
                    stack_to_append=stack,
                )

                while len(self.cards.front) < self.front_card_size:
                    self.cards.front.append(self.cards.ligretto.pop())
            except AlreadyThereException:
                pass

    def refill_front_from_ligretto(self):
        if len(self.cards.front) < self.front_card_size:
            self.cards.front.append(self.cards.ligretto.pop())

    def check_stack_for_card(self, stack, number_to_find, color) -> bool:
        card = stack[number_to_find]
        self.check_for_card(card, number_to_find, color)

    def check_for_card(self, card, number_to_find, color) -> bool:
        try:
            if color:
                return card.number == number_to_find and card.color == color
            return card.number == number_to_find
        except IndexError:
            return False

    def check_for_one_next(
        self, cards_to_pop, game, number_to_find=1, color=None, stack_to_append=None
    ):
        try:
            top_card = cards_to_pop[-1]
            if not self.check_for_card(top_card, number_to_find, color):
                return

            if not stack_to_append:
                game.append_stack(top_card)
                cards_to_pop.pop()
                return

            else:
                if stack_to_append[-1].number == cards_to_pop[-1].number:
                    raise AlreadyThereException("No")
                print(
                    f"next: Ich lege eine {number_to_find} auf die {stack_to_append[-1].number} in die Mitte! 1."
                )
                stack_to_append.append(cards_to_pop.pop())
        except IndexError:
            pass

    def check_for_one(
        self, cards_to_pop, cards_to_fill, game, number_to_find=1, color=None, stack_to_append=None
    ):
        number_list = self.cards.to_number_list(cards_to_pop)
        if number_to_find not in number_list:
            return
        try:
            index_of_number = number_list.index(number_to_find)
            if not self.check_for_card(cards_to_pop[index_of_number], number_to_find, color):
                return
            if not stack_to_append:
                if not color or color == cards_to_pop[index_of_number].color:
                    game.append_stack(card=cards_to_pop.pop(index_of_number))
                    print("ich lege eine eins raus")
            else:
                if stack_to_append[-1].number == cards_to_pop[index_of_number].number:
                    raise AlreadyThereException
                    # if not color or color == cards_to_pop[index_of_number].color:
                print(
                    f"next: Ich lege eine {number_to_find} auf die {stack_to_append[-1].number} in die Mitte! 2. {color} {cards_to_pop[index_of_number].color}"
                )
                stack_to_append.append(cards_to_pop.pop(index_of_number))

            # cards_to_pop[index_of_number] = cards_to_fill.pop()
            self.check_for_one(
                cards_to_pop,
                cards_to_fill,
                game,
                number_to_find,
                color=color,
                stack_to_append=stack_to_append,
            )

        except ValueError:
            print("error")
        except IndexError:
            print("index error")
