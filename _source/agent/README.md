# _source/agent : source complète du site (générateur unique)

Ce dossier n'est pas publié sur le site (Jekyll ignore les dossiers en « _ » : ne jamais créer de `.nojekyll`).
Le dépôt est public sur GitHub : aucun secret ni note personnelle ici.

Depuis le 2026-10-18, **toutes les pages du site** sont générées par `outils/build.py` à partir de `contenu/` :
y compris les 8 pages de `_source/claude/` (Marrakech la nuit, Maroc sûr, Taxis avec l'outil « Ce prix est-il normal ? »,
Prix au Maroc, FR + EN), reprises telles quelles dans `contenu/`. `_source/claude/build_all.py` n'est plus nécessaire :
le relancer après une régénération par build.py n'est pas utile et peut créer des écarts.

## Contenu
- `contenu/fr|en/*.html` : un fichier par page. Première ligne : métadonnées JSON (`path`, `alt` = traduction, `type`
  home|article, `title` = h1, `seo_title` = <title>, `description`, `crumb` = rubrique, `short` = libellé des cartes et
  du pied de page, `image` = clé de `outils/images.json`, `published`, `updated`), puis le corps HTML de `<main>`.
- `outils/build.py` : génère tout le site dans `site/` (en-tête, balise Pinterest, script Travelpayouts 586964,
  JSON-LD Article + FAQPage tiré de la section `id="faq"`, cartes d'accueil, pied de page, sitemap).
- `static/` : fichiers copiés tels quels (`llms.txt`, `robots.txt`, `CNAME`, `404.html`, `style.css`, images, polices).
- `outils/synchro.py`, `outils/publier.py` : outils de l'agent quotidien (le jeton n'est pas dans le dépôt).
- `outils/regles-seo.md` : règles SEO communes à tous les agents (Google : guide SEO, règles anti-spam, contenu IA,
  sources de vécu, contrôle mensuel des mises à jour de Google).
- `outils/sources_vecu.py` : chercher, enregistrer et vérifier les sources de vécu d'un article
  (`contenu/sources/<slug>.json`). Apport de l'auteur : `contenu/vecu/<slug>.md`. Brouillons : `contenu/brouillons/`.
- `outils/skills/<nom>/SKILL.md` : skills pour agents IA ; build.py les publie en archive `.tar.gz` reproductible dans
  `/.well-known/agent-skills/` (+ `index.json` et `/.well-known/ai-catalog.json`). `static/_config.yml` fait inclure
  `.well-known` par Jekyll. Jamais de SKILL.md à en-tête YAML dans `static/` (Jekyll le transformerait en HTML).
- Jamais publiés ici : `outils/routine-quotidienne.md`, `contenu/vecu/`, `contenu/brouillons/`, fichiers `.bak` (synchro.py).
- Type de page `page` (À propos, Confidentialité) : sans date ni photo, liée depuis le pied de page.

## Méthode commune
1. Récupérer le dépôt (`git pull`).
2. Modifier `_source/agent/contenu/` (nouvel article : un fichier FR et un EN avec `alt` croisés ; mettre aussi à jour
   `static/llms.txt`).
3. Générer : depuis `_source/agent/`, `python3 outils/build.py` écrit dans `_source/agent/site/` ; copier ce dossier à la
   racine du dépôt (sans supprimer `_source/`).
4. Committer la source et le site dans le même commit.

## Règles du site

### Taille minimale du texte (2026-12-07, abdallah : « texte trop petit ici!!! »)
- Aucun texte visible sous **14 px** servis (0,875 rem), sur PC comme sur téléphone, dans toutes les langues : catégories, dates, légendes, crédits photo, pied de page, mentions, onglets, boutons, formulaires.
- Cartes d'articles : catégorie ≥ 14 px, date et temps de lecture ≥ 14,4 px, extrait ≥ 15 px, titre ≥ 16,8 px. Texte courant des articles ≥ 16 px.
- Dans `static/style.css`, jamais de `font-size` sous `.875rem`, jamais en px sous 14. Une page ou un contenu avec son propre style (ex. vérificateur de taxi) suit la même règle.
- **Contrôle** (avant et après chaque changement de style ou de gabarit) : `node outils/controle-tailles.js https://moroccofanguide.com` (toutes les pages du sitemap, 320/390/1280 px, hors cache). Sort « OK » ou la liste des textes trop petits. À lancer aussi à J+1 et J+3.

## Hébergement (depuis le 19/12/2026)
moroccofanguide.com est servi par le Worker Cloudflare « moroccofanguide » ; GitHub reste la source. Après tout push hors
publier.py : `python3 -I outils/cloudflare/deployer.py`. Retour à GitHub Pages : sujet moroccofanguide-refonte-ui, essai-workers/bascule.py retour.
