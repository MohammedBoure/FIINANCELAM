"""
Module de conversion de nombres en lettres en français avec gestion des dinars algériens et centimes.
"""

UNITS = {
    0: "zéro", 1: "un", 2: "deux", 3: "trois", 4: "quatre", 5: "cinq",
    6: "six", 7: "sept", 8: "huit", 9: "neuf", 10: "dix",
    11: "onze", 12: "douze", 13: "treize", 14: "quatorze", 15: "quinze",
    16: "seize", 17: "dix-sept", 18: "dix-huit", 19: "dix-neuf"
}

TENS = {
    20: "vingt", 30: "trente", 40: "quarante", 50: "cinquante",
    60: "soixante", 70: "soixante-dix", 80: "quatre-vingt", 90: "quatre-vingt-dix"
}


def _int_to_french_under_100(n: int) -> str:
    if n < 20:
        return UNITS[n]
    
    tens_val = (n // 10) * 10
    unit_val = n % 10

    if tens_val == 70:
        if unit_val == 1:
            return "soixante-et-onze"
        return f"soixante-{UNITS[10 + unit_val]}"
    
    if tens_val == 80:
        if unit_val == 0:
            return "quatre-vingts"
        return f"quatre-vingt-{UNITS[unit_val]}"
    
    if tens_val == 90:
        return f"quatre-vingt-{UNITS[10 + unit_val]}"

    if unit_val == 1:
        return f"{TENS[tens_val]}-et-un"
    elif unit_val > 0:
        return f"{TENS[tens_val]}-{UNITS[unit_val]}"
    else:
        return TENS[tens_val]


def _int_to_french_under_1000(n: int) -> str:
    if n < 100:
        return _int_to_french_under_100(n)
    
    hundreds = n // 100
    rem = n % 100

    if hundreds == 1:
        h_str = "cent"
    else:
        h_str = f"{UNITS[hundreds]} cent"
        if rem == 0:
            h_str += "s"

    if rem > 0:
        return f"{h_str} {_int_to_french_under_100(rem)}"
    return h_str


def int_to_french(n: int) -> str:
    if n == 0:
        return "zéro"
    if n < 0:
        return "moins " + int_to_french(-n)

    chunks = []
    # billions, millions, thousands, units
    scales = [
        (10**9, "milliard", "milliards"),
        (10**6, "million", "millions"),
        (10**3, "mille", "mille"),
        (1, "", "")
    ]

    remaining = n
    for scale, sing, plur in scales:
        if remaining >= scale:
            count = remaining // scale
            remaining %= scale
            if scale == 1000:
                if count == 1:
                    chunks.append("mille")
                else:
                    chunks.append(f"{_int_to_french_under_1000(count)} mille")
            elif scale > 1000:
                word = sing if count == 1 else plur
                chunks.append(f"{_int_to_french_under_1000(count)} {word}")
            else:
                chunks.append(_int_to_french_under_1000(count))

    return " ".join(chunks)


def amount_to_french_words(amount: float, currency_name="dinars algériens", centimes_name="centimes") -> str:
    """
    Convert a numeric currency amount into French words.
    Example: 3324.50 -> "Trois mille trois cent vingt-quatre dinars algériens et cinquante centimes"
    """
    try:
        amount = round(float(amount), 2)
    except (ValueError, TypeError):
        return ""

    integer_part = int(abs(amount))
    cents_part = int(round((abs(amount) - integer_part) * 100))

    words_int = int_to_french(integer_part)
    words_int = words_int[0].upper() + words_int[1:] if words_int else "Zéro"

    if integer_part == 1:
        if currency_name == "dinars algériens":
            curr = "dinar algérien"
        elif currency_name.endswith("s"):
            curr = currency_name[:-1]
        else:
            curr = currency_name
    else:
        curr = currency_name

    cents_str = _int_to_french_under_100(cents_part)
    if cents_part == 1 and centimes_name.endswith("s"):
        cent_unit = centimes_name[:-1]
    else:
        cent_unit = centimes_name

    if cents_part > 0:
        return f"{words_int} {curr} et {cents_str} {cent_unit}"
    else:
        return f"{words_int} {curr} et zéro centime"
