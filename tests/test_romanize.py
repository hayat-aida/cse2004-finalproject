from app.services.romanize import has_geez, romanize


def test_common_words():
    assert romanize("ሐረሪ") == "harari"
    assert romanize("ጌይ ሲናን") == "gey sinan"
    assert romanize("ሐማል") == "hamal"
    assert romanize("ጡጥ") == "tut"


def test_word_initial_sixth_order_gets_i():
    assert romanize("ይቀራል") == "yiqaral"
    assert romanize("እንታ") == "inta"


def test_punctuation_and_latin_passthrough():
    assert romanize("ሊጂ ኪታብ ይቀራል።") == "liji kitab yiqaral."
    assert romanize("ጌይ አሐድ ጊዲር መጋላንቴ፡፡") == "gey ahad gidir magalante."
    assert romanize("hello") == "hello"


def test_has_geez():
    assert has_geez("ሐማል") and not has_geez("hamal")
