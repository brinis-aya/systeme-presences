"""Page Flet simulée : suffit à exécuter les vues sans navigateur (aucun rendu graphique)."""


class FausseDialogue:
    pass


class FausseTache:
    def __init__(self, coro_fn):
        self.coro_fn, self.annulee = coro_fn, False

    def cancel(self):
        self.annulee = True


class FaussePage:
    def __init__(self, largeur=1280):
        self.width = largeur
        self.controls = []
        self.title = ""
        self.nb_updates = 0
        self.dialogue = None
        self.on_resize = None

    def add(self, *controles):
        self.controls.extend(controles)

    def update(self, *_):
        self.nb_updates += 1

    def show_dialog(self, dialogue):
        self.dialogue = dialogue

    def pop_dialog(self):
        self.dialogue = None

    def run_task(self, coro_fn, *args):
        self.tache = FausseTache(coro_fn)
        return self.tache


def texte_bandeau(bandeau):
    return bandeau.content.controls[1].value if bandeau.visible and bandeau.content else None
