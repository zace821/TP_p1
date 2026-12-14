"""
Kort beskrivning
"""

__author__ = "Zacarias Salazar Åkerström"
__version__ = "0.0.1"
__email__ = "zacariasmagnusjunior.salazarakerstrom@elev.ga.dbgy.se"
import csv
import curses
import locale


FILENAME = 'recept_lista.csv'


def format_currency(value):
    return locale.currency(value, grouping=True)


# ---------------------------------------------------------------
# Fil-hantering
# ---------------------------------------------------------------

def load_data(filename):
    recipes = []
    with open(filename, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        for row in reader:
            recipes.append(
                {
                    "id": int(row['id']),
                    "name": row['name'],
                    "desc": row['desc'],
                    "price": float(row['price']),
                    "quantity": int(row['quantity'])
                }
            )
    return recipes


def save_data(filename, recipes):
    with open(filename, 'w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=["id", "name", "desc", "price", "quantity"])
        writer.writeheader()
        writer.writerows(recipes)


# ---------------------------------------------------------------
# Curses-hjälpfunktioner för säker utskrift och inmatning
# ---------------------------------------------------------------

def safe_addstr(stdscr, y, x, text):
    """Skriver ut text utan att krascha om fönstret är för litet."""
    max_y, max_x = stdscr.getmaxyx()
    if y < 0 or y >= max_y or x < 0 or x >= max_x:
        return
    available_width = max_x - x - 1
    if available_width > 0:
        stdscr.addstr(y, x, str(text)[:available_width])


def safe_clrtoeol(stdscr, y, x=0):
    """Rensar raden utan att krascha om y ligger utanför fönstret."""
    max_y, max_x = stdscr.getmaxyx()
    if 0 <= y < max_y and 0 <= x < max_x:
        stdscr.move(y, x)
        stdscr.clrtoeol()


def get_input(stdscr, y, x, prompt):
    """Motsvarar input() men anpassar prompten efter fönsterbredden."""
    max_y, max_x = stdscr.getmaxyx()
    if y >= max_y:
        y = max_y - 1

    # Lämna minst 10 tecken till höger för användarens svar
    max_prompt_len = max(1, max_x - x - 10)
    visible_prompt = prompt[:max_prompt_len]

    safe_addstr(stdscr, y, x, visible_prompt)
    safe_clrtoeol(stdscr, y, x + len(visible_prompt))
    curses.curs_set(1)
    curses.echo()
    stdscr.refresh()

    input_x = min(x + len(visible_prompt), max_x - 2)
    max_input_len = max(1, max_x - input_x - 1)
    raw_bytes = stdscr.getstr(y, input_x, max_input_len)

    curses.noecho()
    curses.curs_set(0)
    return raw_bytes.decode("utf-8", errors="replace").strip()


def wait_for_key(stdscr, y, message="Tryck på valfri tangent för att fortsätta..."):
    """Motsvarar input('Tryck Enter...') med valfri tangent."""
    max_y, _ = stdscr.getmaxyx()
    y = min(y, max_y - 1)
    safe_addstr(stdscr, y, 0, message)
    safe_clrtoeol(stdscr, y, len(message))
    stdscr.refresh()
    stdscr.getch()


def ask_text(stdscr, y, prompt, default=None):
    while True:
        value = get_input(stdscr, y, 0, prompt)
        if value:
            safe_clrtoeol(stdscr, y + 1, 0)
            return value
        if default is not None:
            safe_clrtoeol(stdscr, y + 1, 0)
            return default
        safe_addstr(stdscr, y + 1, 0, "Fältet får inte vara tomt.")


def ask_number(stdscr, y, prompt, number_type, default=None):
    while True:
        value = get_input(stdscr, y, 0, prompt).replace(',', '.')
        if value == '' and default is not None:
            safe_clrtoeol(stdscr, y + 1, 0)
            return default
        try:
            number = number_type(value)
            if number < 0:
                safe_addstr(stdscr, y + 1, 0, "Värdet får inte vara negativt.")
                continue
            safe_clrtoeol(stdscr, y + 1, 0)
            return number
        except ValueError:
            safe_addstr(stdscr, y + 1, 0, "Ogiltigt tal, försök igen.")


def ask_recipe_number(stdscr, y, recipes, action):
    option = get_input(stdscr, y, 0, f"Vilket recept vill du {action}? [nummer, Enter = avbryt]: ")
    if option.isdigit() and 0 < int(option) <= len(recipes):
        return recipes[int(option) - 1]['id']
    if option:
        safe_addstr(stdscr, y + 1, 0, "Ogiltigt nummer.")
        wait_for_key(stdscr, y + 2)
    return None


# ---------------------------------------------------------------
# Vyer och CRUD-funktioner
# ---------------------------------------------------------------

def list_recipes(stdscr, recipes):
    """Ritar tabellen och returnerar nästa lediga radnummer (y)."""
    max_y, _ = stdscr.getmaxyx()
    max_list_y = max(3, max_y - 6)

    safe_addstr(stdscr, 0, 0, f"{'#':<4}{'Namn':<40}{'Pris':>15}{'Antal':>10}")
    safe_addstr(stdscr, 1, 0, "-" * 69)

    y = 2
    shown = 0
    for idx, recipe in enumerate(recipes, start=1):
        if y >= max_list_y:
            safe_addstr(stdscr, y, 0, f"... ({len(recipes) - shown} recept dolda - gör fönstret större)")
            y += 1
            break

        name = recipe['name'][:39]
        price = format_currency(recipe['price'])
        quantity = recipe['quantity']
        safe_addstr(stdscr, y, 0, f"{idx:<4}{name:<40}{price:>15}{quantity:>10}")
        y += 1
        shown += 1

    total = sum(r['price'] * r['quantity'] for r in recipes)
    safe_addstr(stdscr, y, 0, "-" * 69)
    y += 1
    safe_addstr(stdscr, y, 0, f"{len(recipes)} recept  |  Totalt lagervärde: {format_currency(total)}")
    return y + 2


def get_recipe(id, recipes):
    for recipe in recipes:
        if recipe['id'] == id:
            return recipe
    return None


def view_recipe(stdscr, id, recipes):
    stdscr.clear()
    recipe = get_recipe(id, recipes)

    safe_addstr(stdscr, 0, 0, f"ID:          {recipe['id']}")
    safe_addstr(stdscr, 1, 0, f"Namn:        {recipe['name']}")
    safe_addstr(stdscr, 2, 0, f"Beskrivning: {recipe['desc']}")
    safe_addstr(stdscr, 3, 0, f"Pris:        {format_currency(recipe['price'])}")
    safe_addstr(stdscr, 4, 0, f"Antal:       {recipe['quantity']}")


def add_recipe(stdscr, recipes):
    stdscr.clear()
    safe_addstr(stdscr, 0, 0, "Lägg till nytt recept")

    name = ask_text(stdscr, 2, "Namn: ")
    desc = ask_text(stdscr, 4, "Beskrivning: ")
    price = ask_number(stdscr, 6, "Pris: ", float)
    quantity = ask_number(stdscr, 8, "Antal: ", int)

    if recipes:
        new_id = max(recipes, key=lambda r: r['id'])['id'] + 1
    else:
        new_id = 1

    recipes.append(
        {
            "id": new_id,
            "name": name,
            "desc": desc,
            "price": price,
            "quantity": quantity
        }
    )
    safe_addstr(stdscr, 10, 0, f"'{name}' har lagts till.")


def remove_recipe(stdscr, y, id, recipes):
    recipe = get_recipe(id, recipes)
    if recipe is None:
        safe_addstr(stdscr, y, 0, "Receptet hittades inte.")
        return False

    confirm = get_input(stdscr, y, 0, f"Ta bort '{recipe['name']}'? [j/n]: ").lower()
    if confirm == 'j':
        recipes.remove(recipe)
        safe_addstr(stdscr, y + 1, 0, f"'{recipe['name']}' har tagits bort.")
        return True

    safe_addstr(stdscr, y + 1, 0, "Avbrutet.")
    return False


def edit_recipe(stdscr, id, recipes):
    recipe = get_recipe(id, recipes)
    stdscr.clear()
    safe_addstr(stdscr, 0, 0, "Ändra recept (tryck Enter för att behålla nuvarande värde)")

    recipe['name'] = ask_text(stdscr, 2, f"Namn [{recipe['name']}]: ", recipe['name'])
    recipe['desc'] = ask_text(stdscr, 4, f"Beskrivning [{recipe['desc']}]: ", recipe['desc'])
    recipe['price'] = ask_number(stdscr, 6, f"Pris [{recipe['price']}]: ", float, recipe['price'])
    recipe['quantity'] = ask_number(stdscr, 8, f"Antal [{recipe['quantity']}]: ", int, recipe['quantity'])

    safe_addstr(stdscr, 10, 0, f"'{recipe['name']}' har uppdaterats.")


# ---------------------------------------------------------------
# Huvudprogram
# ---------------------------------------------------------------

def main(stdscr):
    try:
        locale.setlocale(locale.LC_ALL, 'sv_SE.UTF-8')
    except locale.Error:
        locale.setlocale(locale.LC_ALL, 'Swedish_Sweden')

    curses.curs_set(0)
    recipes = load_data(FILENAME)

    while True:
        stdscr.clear()
        next_y = list_recipes(stdscr, recipes)

        prompt = "[#] Visa | [L] Lägg till | [T] Ta bort | [E] Ändra | [Q] Avsluta: "
        option = get_input(stdscr, next_y, 0, prompt).upper()

        if option.isdigit():
            idx = int(option)
            if 0 < idx <= len(recipes):
                view_recipe(stdscr, recipes[idx - 1]['id'], recipes)
                wait_for_key(stdscr, 6, "Tryck på valfri tangent för att gå tillbaka...")

        elif option == 'L':
            add_recipe(stdscr, recipes)
            save_data(FILENAME, recipes)
            wait_for_key(stdscr, 12)

        elif option == 'T':
            id = ask_recipe_number(stdscr, next_y + 1, recipes, "ta bort")
            if id is not None:
                if remove_recipe(stdscr, next_y + 2, id, recipes):
                    save_data(FILENAME, recipes)
                wait_for_key(stdscr, next_y + 4)

        elif option == 'E':
            id = ask_recipe_number(stdscr, next_y + 1, recipes, "ändra")
            if id is not None:
                edit_recipe(stdscr, id, recipes)
                save_data(FILENAME, recipes)
                wait_for_key(stdscr, 12)

        elif option == 'Q':
            save_data(FILENAME, recipes)
            safe_addstr(stdscr, next_y + 2, 0, "Hej då!")
            stdscr.refresh()
            curses.napms(600)
            break


if __name__ == "__main__":
    curses.wrapper(main)