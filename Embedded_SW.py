import random
import time

# ---- 출처: 노션 3단계 test_display.py (그대로) ----
import board, digitalio
from PIL import Image, ImageDraw
from adafruit_rgb_display import st7789
# ---- 출처 끝 ----
from PIL import ImageFont

# ---- 출처: 노션 3단계 test_display.py (원문의 주석 한 줄을 빼고, cs_pin과 rotation·y_offset을 수정) ----
cs_pin  = None
dc_pin  = digitalio.DigitalInOut(board.D25)
rst_pin = digitalio.DigitalInOut(board.D24)

backlight = digitalio.DigitalInOut(board.D26)
backlight.switch_to_output()
backlight.value = True

spi = board.SPI()
disp = st7789.ST7789(
    spi, width=240, height=240, rotation=180, y_offset=80,
    cs=cs_pin, dc=dc_pin, rst=rst_pin, baudrate=24000000,
)

img = Image.new("RGB", (disp.width, disp.height))
draw = ImageDraw.Draw(img)
# ---- 출처 끝 ----

FONT_FILE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BIG = ImageFont.truetype(FONT_FILE, 72)
TITLE = ImageFont.truetype(FONT_FILE, 40)
SMALL = ImageFont.truetype(FONT_FILE, 20)
TINY = ImageFont.truetype(FONT_FILE, 15)

# ---- 출처: 노션 4단계 joytest.py (PINS에서 쓰는 버튼 4개만 남기고 이름을 LEFT/RIGHT/A/B로 바꿈) ----
PINS = {
    "LEFT": board.D27, "RIGHT": board.D23,
    "A": board.D5, "B": board.D6,
}

btns = {}
for name, pin in PINS.items():
    b = digitalio.DigitalInOut(pin)
    b.direction = digitalio.Direction.INPUT
    b.pull = digitalio.Pull.UP
    btns[name] = b
# ---- 출처 끝 ----

CARDS = []
for suit in ["S", "H", "C", "D"]:
    for rank in ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]:
        CARDS.append(suit + rank)

NAMES = ["HIGH CARD", "ONE PAIR", "TWO PAIR", "TRIPLE", "STRAIGHT",
         "FLUSH", "FULL HOUSE", "FOUR CARD", "STRAIGHT FLUSH"]


def hand_key(cards):
    values = []
    for c in cards:
        v = c % 13 + 1
        if v == 1:
            v = 14
        values.append(v)
    values.sort(reverse=True)

    count = {}
    for v in values:
        if v in count:
            count[v] = count[v] + 1
        else:
            count[v] = 1

    pairs = []
    for v in count:
        pairs.append([count[v], v])
    pairs.sort(reverse=True)
    counts = []
    order = []
    for p in pairs:
        counts.append(p[0])
        order.append(p[1])

    if values == [14, 5, 4, 3, 2]:
        values = [5, 4, 3, 2, 1]
        order = [5, 4, 3, 2, 1]

    if counts == [4, 1]:
        kind = 7
    elif counts == [3, 2]:
        kind = 6
    elif counts == [3, 1, 1]:
        kind = 3
    elif counts == [2, 2, 1]:
        kind = 2
    elif counts == [2, 1, 1, 1]:
        kind = 1
    else:
        kind = 0

    flush = True
    for c in cards:
        if c // 13 != cards[0] // 13:
            flush = False
    straight = False
    if len(counts) == 5 and values[0] - values[4] == 4:
        straight = True

    if straight and flush:
        kind = 8
    elif flush:
        kind = 5
    elif straight:
        kind = 4

    return [kind] + order


COMBOS = {}
for a in range(1, 14):
    for b in range(a, 14):
        for c in range(b, 14):
            for d in range(c, 14):
                for e in range(d, 14):
                    if a == e:
                        continue
                    need = {}
                    for r in [a, b, c, d, e]:
                        if r in need:
                            need[r] = need[r] + 1
                        else:
                            need[r] = 1
                    total = a + b + c + d + e
                    if total not in COMBOS:
                        COMBOS[total] = []
                    COMBOS[total].append(need)


def candidates(n, deck):
    out = []
    for need in COMBOS[n]:
        suits = {}
        for r in need:
            suits[r] = []
            for s in range(4):
                if deck[s * 13 + r - 1] is not None:
                    suits[r].append(s)

        possible = True
        for r in need:
            if len(suits[r]) < need[r]:
                possible = False
        if not possible:
            continue

        cards = []
        for r in need:
            for i in range(need[r]):
                cards.append(suits[r][i] * 13 + r - 1)
        out.append(cards)

        if len(need) == 5:
            for s in range(4):
                flush = []
                for r in need:
                    flush.append(s * 13 + r - 1)
                all_left = True
                for card in flush:
                    if deck[card] is None:
                        all_left = False
                if all_left:
                    out.append(flush)

    out.sort(key=hand_key, reverse=True)
    return out


def can_make(n, counts):
    for need in COMBOS[n]:
        enough = True
        for r in need:
            if counts[r] < need[r]:
                enough = False
        if enough:
            return True
    return False


def best_hand(n, deck, others):
    cands = candidates(n, deck)
    for cards in cands:
        counts = {}
        for r in range(1, 14):
            counts[r] = 0
        for c in range(52):
            if deck[c] is not None and c not in cards:
                counts[c % 13 + 1] = counts[c % 13 + 1] + 1

        safe = True
        for o in others:
            if not can_make(o, counts):
                safe = False
        if safe:
            return cards

    if len(cands) > 0:
        return cands[0]
    return None

class Game:
    def __init__(self, rng):
        while True:
            cards = list(range(52))
            rng.shuffle(cards)
            nums = []
            for i in range(10):
                total = 0
                for c in cards[i * 5:i * 5 + 5]:
                    total = total + c % 13 + 1
                nums.append(total)
            if len(set(nums)) == 10:
                break
        self.nums = [sorted(nums[:5]), sorted(nums[5:])]
        self.deck = list(CARDS)
        self.wins = [0, 0]

    def over(self):
        if self.wins[0] >= 3 or self.wins[1] >= 3:
            return True
        if len(self.nums[0]) == 0:
            return True
        return False

    def cpu_choice(self):
        cpu = self.nums[1]
        best_i = 0
        best_key = None
        for i in range(len(cpu)):
            others = cpu[:i] + cpu[i + 1:]
            h = best_hand(cpu[i], self.deck, others)
            if h is None:
                key = []
            else:
                key = hand_key(h)
            if best_key is None or key > best_key:
                best_i = i
                best_key = key
        return best_i

    def play(self, mi, ci):
        my_num = self.nums[0].pop(mi)
        cpu_num = self.nums[1].pop(ci)
        rest = self.nums[0] + self.nums[1]

        my_hand = best_hand(my_num, self.deck, rest + [cpu_num])
        cpu_hand = best_hand(cpu_num, self.deck, rest + [my_num])

        my_key = []
        if my_hand is not None:
            my_key = hand_key(my_hand)
        cpu_key = []
        if cpu_hand is not None:
            cpu_key = hand_key(cpu_hand)

        if my_key > cpu_key:
            winner = 0
        elif cpu_key > my_key:
            winner = 1
        else:
            winner = None
        if winner is not None:
            self.wins[winner] = self.wins[winner] + 1

        if my_hand is not None:
            for c in my_hand:
                self.deck[c] = None
        if cpu_hand is not None:
            for c in cpu_hand:
                self.deck[c] = None

        self.last = ([my_num, cpu_num], [my_hand, cpu_hand], winner)

def sort_for_display(h):
    count = {}
    for c in h:
        r = c % 13
        if r in count:
            count[r] = count[r] + 1
        else:
            count[r] = 1
    items = []
    for c in h:
        v = c % 13 + 1
        if v == 1:
            v = 14
        items.append([-count[c % 13], -v, c])
    items.sort()
    result = []
    for item in items:
        result.append(item[2])
    return result


def draw_hand(game, side, y):
    nums, hands, winner = game.last
    h = hands[side]
    if side == 0:
        title = "YOU " + str(nums[0])
    else:
        title = "CPU " + str(nums[1])
    if winner == side:
        title = title + "  WIN"
    draw.text((8, y), title, font=SMALL)
    if h is None:
        draw.text((8, y + 24), "NO HAND", font=SMALL)
        return
    draw.text((8, y + 24), NAMES[hand_key(h)[0]], font=SMALL)
    line = ""
    for c in sort_for_display(h):
        line = line + CARDS[c] + " "
    draw.text((8, y + 48), line, font=SMALL)


def draw_screen(game, cursor, result, info, title):
    draw.rectangle((0, 0, 239, 239), fill=(0, 0, 0))                    # 출처: 노션 3단계 (화면 지우기)
    if title:
        draw.text((120, 80), "NUMBERS", font=TITLE, anchor="mm")
        draw.text((120, 125), "POKER", font=TITLE, anchor="mm")
        draw.text((120, 195), "PRESS A", font=SMALL, anchor="mm")
    elif info:
        score = "YOU " + str(game.wins[0]) + " - " + str(game.wins[1]) + " CPU"
        draw.text((120, 8), score, font=SMALL, anchor="mt")
        for s in range(4):
            line = "SHCD"[s]
            for c in range(s * 13, s * 13 + 13):
                if game.deck[c] is None:
                    line = line + " " + CARDS[c][1:]
            draw.text((6, 60 + s * 36), line, font=TINY)
    elif result:
        draw_hand(game, 1, 28)
        draw_hand(game, 0, 128)
    elif game.over():
        if game.wins[0] > game.wins[1]:
            draw.text((120, 120), "WIN", font=BIG, anchor="mm")
        elif game.wins[1] > game.wins[0]:
            draw.text((120, 120), "LOSE", font=BIG, anchor="mm")
        else:
            draw.text((120, 120), "DRAW", font=BIG, anchor="mm")
    else:
        draw.text((120, 120), str(game.nums[0][cursor]), font=BIG, anchor="mm")
    disp.image(img)                                                     # 출처: 노션 3단계 (화면 전송)

rng = random.Random()
game = Game(rng)
cursor = 0
result = False
info = False
title = True
draw_screen(game, cursor, result, info, title)
try:
    while True:                                                   # 출처: 노션 4단계 joytest.py (수정: 20초 제한 → 무한 반복)
        pressed = [n for n, b in btns.items() if not b.value]     # 출처: 노션 4단계 joytest.py
        if pressed:                                               # 출처: 노션 4단계 joytest.py
            b = pressed[0]
            if title:
                if b == "A":
                    title = False
            elif b == "B":
                if info:
                    info = False
                else:
                    info = True
            elif info:
                pass
            elif result:
                if b == "A":
                    result = False
            elif game.over():
                if b == "A":
                    game = Game(rng)
                    cursor = 0
            elif b == "RIGHT":
                cursor = cursor + 1
                if cursor >= len(game.nums[0]):
                    cursor = 0
            elif b == "LEFT":
                cursor = cursor - 1
                if cursor < 0:
                    cursor = len(game.nums[0]) - 1
            elif b == "A":
                game.play(cursor, game.cpu_choice())
                cursor = 0
                result = True
            draw_screen(game, cursor, result, info, title)
            while not btns[b].value:
                time.sleep(0.01)
            time.sleep(0.05)
        time.sleep(0.01)                                          # 출처: 노션 4단계 joytest.py
except KeyboardInterrupt:
    backlight.value = False
