"""Mai multe comune pe același site (judetularges.ro/web/leresti): fiecare citește doar paginile ei."""
from monitor_colector import national as n


def test_doar_paginile_comunei():
    c = n.Colectare({"slug": "leresti", "nume": "Lerești", "site": "https://www.judetularges.ro/web/leresti"}, ses=object())
    b = "https://www.judetularges.ro"
    assert c.al_nostru(b + "/web/leresti/monitor-oficial-local") and c.al_nostru(b + "/en/web/leresti/informatii") and c.al_nostru(b + "/documents/149393/2838192/H_17.pdf/dd3aa254-f391-4f0f-9c13-0f06cccf9884")
    assert not c.al_nostru(b + "/web/lerestii-noi") and not c.al_nostru(b + "/acasa") and not c.al_nostru("https://alt.ro/web/leresti")
    o = n.Colectare({"slug": "x", "nume": "X", "site": "https://primariax.ro/"}, ses=object())
    assert o.al_nostru("https://www.primariax.ro/orice")


def test_fara_sesiune_in_adresa():
    L = n.citeste('<a href="/web/leresti/consiliul-local;jsessionid=B8AE49295B35DA51">Consiliul local</a>', "https://www.judetularges.ro/web/leresti")
    assert L[0][0] == "https://www.judetularges.ro/web/leresti/consiliul-local"
