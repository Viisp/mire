# Mire

Viseur personnalisable affiché par-dessus tes jeux, pour Windows. Une fenêtre transparente, toujours au premier plan, qui laisse passer tous les clics : elle ne touche pas au jeu, elle se pose par-dessus.

## Ce que ça fait

- **Éditeur de viseur** avec aperçu agrandi sur quatre décors (béton, nuit, herbe, sable), règle graduée en pixels réels et cadre 1:1.
  Branches (chacune activable), longueur, épaisseur, écart, rotation, point central rond ou carré, cercle, couleur, opacité, contour, décalage au pixel près.
- **Image perso** : un PNG devient ton viseur (échelle réglable).
- **Profils** : plusieurs viseurs, dupliquer, renommer, supprimer.
- **Catalogue** : 8 modèles et 54 réticules de joueurs connus, avec recherche. On peut aussi coller un code de réticule partagé pour l'importer.
- **Raccourcis globaux** (fonctionnent en jeu) : `F8` afficher / masquer, `F9` profil suivant. Modifiables.
- Choix de l'écran, démarrage avec Windows, démarrage réduit, icône près de l'horloge, une seule instance.

## Lancer en développement

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
.venv/Scripts/python main.py
```

`lancer.vbs` démarre l'app sans console ; `make_shortcuts.ps1` crée les raccourcis (bureau, menu Démarrer) avec l'identité `Tom.Mire`, pour un seul bouton et la bonne icône dans la barre des tâches.

## Installateur

```powershell
pwsh -File packaging\build.ps1
```

PyInstaller fabrique le programme autonome, Inno Setup l'emballe dans `installer\Mire-Setup-1.0.0.exe` (installation sans droits administrateur). Windows SmartScreen peut afficher un avertissement : « Informations complémentaires » puis « Exécuter quand même ».

## Tests

```bash
.venv/Scripts/python -m pytest tests -q
.venv/Scripts/python tests/check_live.py     # vérifications réelles : F8 / F9, clics qui traversent
.venv/Scripts/python tools/screenshots.py    # captures de l'interface dans shots/
```

Les données (profils, réglages, images importées) sont dans `%APPDATA%\Mire`.

## Limites

- Le viseur passe par-dessus les jeux en fenêtré ou en plein écran sans bordure. En plein écran exclusif, certains jeux le masquent.
- À l'import d'un code de réticule, Mire garde un seul jeu de branches (les internes, sinon les externes) et ignore les effets liés au tir et au mouvement.

## Crédits

Logo : tracé généré sur Higgsfield (Recraft, vectoriel), tuile recomposée en code. Catalogue : codes relevés dans une base publique de réticules partagés.
