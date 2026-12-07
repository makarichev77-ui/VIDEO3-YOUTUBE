"""Screen art and picture coverage for Astra's passive-income sketch."""
from pathlib import Path
import runpy

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
shared = runpy.run_path(str(HERE.parent / "05-website" / "assemble.py"))
font = shared["font"]

CAPTIONS = [
    ("Астра, заработай мне денег.", "Только чтобы я ничего не делал."),
    ("А сколько тебя устроит?",),
    ("Хотя бы три тысячи. В месяц.",),
    ("У тебя зал стоит три тысячи в месяц.",),
    ("Погоди. Ты хочешь, чтобы я пошёл в зал?",),
    ("Я хочу узнать, когда ты там был.",),
    ("На прошлой неделе. В приложении.",),
    ("Вот кнопка.", "Отмени продление — и три тысячи останутся у тебя."),
    ("А спортом я тогда как буду заниматься?",),
    ("Так же, как сейчас. Только бесплатно.",),
]
COVERAGE = [
    ((0, "7e2d3c03", 2.4, None), (.54, "dbafb68a", .28, "chat")),
    ((0, "5ef09e44", .33, None),),
    ((0, "89e9cd00", .41, None), (.66, "dbafb68a", .42, "target")),
    ((0, "dbafb68a", .51, "gym"),),
    ((0, "4324c3a1", 5.2, None),),
    ((0, "dbafb68a", .34, "visits"),),
    ((0, "381ab328", .72, None), (.70, "451969e0", .22, None)),
    ((0, "dbafb68a", .53, "visits"), (.38, "df77ee24", .61, None),
     (.60, "dbafb68a", .21, "cancel"), (.83, "dbafb68a", 1.34, "confirmed")),
    ((0, "dbafb68a", 2.19, "confirmed"), (.43, "89e9cd00", .96, None)),
    ((0, "5ef09e44", 1.21, None), (.65, "451969e0", 1.57, None)),
]


def screen(state):
    chat = state in ("chat", "target")
    image = Image.new("RGBA", (1000, 620), "#17252c" if chat else "#e4ece3")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1000, 68), fill="#26353a")
    for x, color in [(26, "#bb7d72"), (46, "#dbab74"), (66, "#9abb99")]:
        draw.ellipse((x, 30, x+8, 38), fill=color)
    draw.rounded_rectangle((132, 12, 861, 54), 13, fill="#19262c", outline="#435151", width=2)
    draw.text((157, 16), "Чат с Астрой" if chat else "Спортзал · Мой абонемент",
              font=font(27, False), fill="#e1e9dd")

    def label(x, y, text, size, color, bold=True):
        while font(size, bold).getlength(text) > 935 - x:
            size -= 1
        draw.text((x, y), text, font=font(size, bold), fill=color)

    if chat:
        draw.rounded_rectangle((156, 125, 950, 290), 26, fill="#365951")
        label(183, 142, "Заработай мне денег", 57, "#fff3df")
        label(184, 211, "Чтобы я ничего не делал", 42, "#c8ddcf", False)
        draw.rounded_rectangle((41, 343, 793, 506), 26, fill="#283b43")
        label(75, 373, "Цель: 3 000 ₽ в месяц" if state == "target" else "Какую сумму хочешь?",
              48, "#ffefd5")
        return image

    label(51, 101, "МОЙ АБОНЕМЕНТ", 40, "#26413d")
    label(47, 159, "3 000 ₽", 88, "#20352f")
    label(411, 205, "в месяц", 44, "#465e55", False)
    draw.line((50, 283, 949, 283), fill="#afc0b5", width=3)
    state_text = {
        "gym": ("Продление включено", "Оплата раз в месяц", "Управлять подпиской"),
        "visits": ("Посещения за месяц", "0 посещений", "Отменить продление"),
        "cancel": ("Отключить продление?", "Абонемент действует до конца месяца", "Подтвердить"),
        "confirmed": ("Продление отменено", "Следующего списания не будет", "Готово"),
    }
    heading, detail, action = state_text[state]
    label(51, 304, heading, 49, "#233f35")
    label(54, 371, detail, 54 if state == "visits" else 36, "#455d51", state == "visits")
    draw.rounded_rectangle((49, 471, 951, 579), 23,
                           fill="#647b6f" if state == "confirmed" else "#28554a")
    label(87, 494, action, 54, "#f5f3df")
    if state == "cancel":
        draw.polygon([(764, 529), (764, 579), (777, 566), (790, 586),
                      (800, 579), (788, 561), (808, 556)], fill="#fbf8e9")
    return image


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, default=shared["default_library"]())
    parser.add_argument("--output", type=Path, default=HERE / "reel-06-money.mp4")
    args = parser.parse_args()
    screens = {state: screen(state) for state in
               ("chat", "target", "gym", "visits", "cancel", "confirmed")}
    shared["render"](args.library, args.output, episode=HERE, coverage=COVERAGE,
                     captions=CAPTIONS, screens=screens, click_state="cancel", click_offset=-.07,
                     status_state="confirmed", title="Астра, заработай мне денег")
