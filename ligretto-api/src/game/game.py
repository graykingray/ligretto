import traceback
from typing import List

from app.api.schemas.v1 import StateV1, MetaV1, PlayerInfoV1
from game.card import GamesCardStack, DecOfCards
from game.exception import NotAllowedException
from game.message_bus import EventBus
from game.player import Player


class Game:
    _stacks: List[GamesCardStack]
    message_bus: EventBus
    dec: DecOfCards
    players: List[Player]

    def register_player(self, name, uuid):
        # Re-login: vorhandenen Player zurückgeben
        existing = next((p for p in self.players if p.uuid == uuid), None)
        if existing:
            if name and existing.name != name:
                existing.name = name
            return existing

        # Limit erreicht?
        if not self.dec.stack_pool:
            raise NotAllowedException("Game is full (no more decks available).")

        player = Player(
            uuid=uuid,
            name=name,
            message_bus=self.message_bus,
            shuffled_cards=self.dec.stack_pool.pop(),
        )
        self.players.append(player)
        return player

    def __init__(self, stacks, message_bus):
        self._stacks = stacks
        self.message_bus = message_bus
        self.dec = DecOfCards()
        self.players = []

    def __repr__(self):
        return str([stack[-1] for stack in self._stacks])

    def _count_played_by_back_color(self):
        counts = {}
        for stack in self._stacks:
            for card in stack:
                color = card.back_color.name.lower()
                counts[color] = counts.get(color, 0) + 1
        return counts

    def max_players(self):
        # belegte + freie decks
        return len(self.players) + len(self.dec.stack_pool)

    def slots_left(self):
        return len(self.dec.stack_pool)

    def to_list(self):
        return [stack[-1] for stack in self._stacks]

    def get_stacks(self):
        return self._stacks

    def append_stack(self, card):
        if 1 == card.number:
            print("ich lege eine eins raus")
            # self.message_bus.publish("all", "muh")
            self._stacks.append(GamesCardStack("theGAME", self.message_bus, card))
            return
        raise NotAllowedException(f"error with new stack {card}")

    def move(self, message, player_uuid):
        try:
            if not message:
                self.get_player_by_name(player_uuid).hand_to_next()
                return
            if len(message) == 1:
                if message == "s":
                    self.get_player_by_name(player_uuid).search_for_move(self)
                    return
                if message == "l":
                    self.get_player_by_name(player_uuid).refill_front_from_ligretto()
                    return
                if (message) == "n":
                    self.get_player_by_name(player_uuid).hand_to_next()
                    return
                source = int(message)
                source_card = self.get_cart_from_player_stack(source, player_uuid)
                self.append_stack(source_card)
                self.pop_card_from_players_stack(source, player_uuid)
            if len(message) == 2:
                source, target = [int(element) for element in message]

                source_card = self.get_cart_from_player_stack(source, player_uuid)
                target_card = self.get_cart_from_game_stack(target)

                if source_card.is_next_card(target_card):
                    self.append_card_to_game_stack(source_card, target)
                    self.pop_card_from_players_stack(source, player_uuid)
        except Exception as e:
            print(f"error in move {e}")
            traceback.print_exc()

    def _safe_top(self, stack):
        return stack[-1].__dict__() if stack and len(stack) > 0 else None

    def _safe_front(self, front, i):
        # front ist vermutlich eine Liste der 5 sichtbaren Karten
        return front[i].__dict__() if front and len(front) > i and front[i] is not None else None

    def get_points_map(self):
        played_counts = self._count_played_by_back_color()
        points_map = {}
        for player in self.players:
            color_name = player.dec_color.name.lower()
            played = played_counts.get(color_name, 0)
            points_map[player.uuid] = played - (player.cards.ligretto_size * 2)
        return points_map

    def get_winner_id(self):
        return next((p.uuid for p in self.players if p.cards.ligretto_size == 0), None)

    def get_game_state_for(
        self,
        uuid,
        started: bool = True,
        round_index: int = 1,
        rounds=None,
        total_points=None,
    ):
        current_player = next(filter(lambda p: p.uuid == uuid, self.players), None)
        table = [card.__dict__() for card in self.to_list()]
        winner = self.get_winner_id()

        player_infos = []
        points_map = self.get_points_map()
        total_points = total_points or {}

        cards = current_player.cards

        hand_cards = self.enrich_hand_cards_if_with_none(cards)
        for player in self.players:
            color_name = player.dec_color.name.lower()
            points = points_map.get(player.uuid, 0)
            total_points_for_player = total_points.get(player.uuid, 0) + points
            player_infos.append(
                PlayerInfoV1(
                    id=player.uuid,
                    name=player.name,
                    color=color_name,
                    ligrettoSize=player.cards.ligretto_size,
                    points=points,
                    totalPoints=total_points_for_player,
                )
            )

        return StateV1(
            type="state",
            version=1,
            youId=uuid,
            meta=MetaV1(
                maxPlayers=5,
                currentPlayers=len(self.players),
                winnerId=winner,
                started=started,
                round=round_index,
                rounds=rounds or [],
            ),
            players=player_infos,
            table=table,
            hand=hand_cards,
            ligrettoSize=current_player.cards.ligretto_size,
        ).model_dump()

    def enrich_hand_cards_if_with_none(self, cards):
        return [
            self._safe_top(cards.bin),  # 0 Hand
            self._safe_front(cards.front, 0),  # 1 F1
            self._safe_front(cards.front, 1),  # 2 F2
            self._safe_front(cards.front, 2),  # 3 F3
            self._safe_front(cards.front, 3),  # 4 F4
            self._safe_front(cards.front, 4),  # 5 F5
            self._safe_top(cards.ligretto),  # 6 Ligretto
        ]

    def get_player_by_name(self, uuid) -> Player:
        return next(iter(filter(lambda player: player.uuid == uuid, self.players)))

    def get_cart_from_player_stack(self, source, player):
        the_player = self.get_player_by_name(player)
        if source == 0:
            return the_player.cards.bin[-1]
        if source > 0 and source < 6:
            return the_player.cards.front[int(source) - 1]
        if source == 6:
            return the_player.cards.ligretto[-1]

    def get_cart_from_game_stack(self, index):
        try:
            return self._stacks[index][-1]
        except Exception:
            print("error appending to stack")

    def append_card_to_game_stack(self, source_card, index):
        self._stacks[index].append(source_card)

    def pop_card_from_players_stack(self, source, player):
        the_player = self.get_player_by_name(player)
        if source == 0:
            return the_player.cards.bin.pop()
        if source > 0 and source < 6:
            return the_player.cards.front.pop(source - 1)
        if source == 6:
            return the_player.cards.ligretto.pop()
