# Digital Media — Lab 2 : FFmpeg, H.264 et AV1

Ce projet réalise les cinq encodages demandés, calcule VMAF et PSNR avec `libvmaf`, puis produit le tableau de résultats et la courbe débit/VMAF. Les résultats proviennent d'une exécution réelle sur la bande-annonce officielle complète de **Big Buck Bunny** en 1080p.

## 1. Source et inspection

- Œuvre : **Big Buck Bunny**, bande-annonce officielle, © 2008 Blender Foundation.
- Licence : [Creative Commons Attribution 3.0 Unported](https://creativecommons.org/licenses/by/3.0/).
- Présentation : [site officiel du film](https://peach.blender.org/trailer-page/).
- Fichier original : [`trailer_1080p.mov`](https://download.blender.org/peach/trailer/trailer_1080p.mov), conservé sans modification dans `source/`.
- Périmètre : toute la vidéo de cette bande-annonce, sans découpage ; il ne s'agit pas du court-métrage complet.

| Propriété | Valeur mesurée avec ffprobe |
|---|---|
| Codec vidéo | H.264, profil Main, niveau 4.0 |
| Résolution | 1920 × 1080, progressif |
| Cadence | 25 images/s |
| Nombre d'images vidéo | 812 |
| Durée du flux vidéo | 32,480 s |
| Débit du flux vidéo source | 7 162 708 bit/s, soit environ 7,163 Mbit/s |
| Format de pixels | yuv420p, 8 bits |
| Couleurs déclarées | BT.709, plage limitée |
| Audio d'origine | AAC, 48 kHz, 5.1 |
| Durée du conteneur | 32,995 s, car l'audio dépasse la vidéo |
| Taille du fichier original | 30 874 052 octets |

La durée utilisée pour les calculs de débit est celle du **flux vidéo**, 32,480 s. Le débit global du conteneur inclut l'audio et n'est donc pas assimilé au débit vidéo.

```sh
ffprobe -v error -show_streams -show_format -of json source/trailer_1080p.mov
```

L'inspection complète est dans `results/source_probe.json`. L'empreinte SHA-256 est enregistrée avant traitement, puis vérifiée après tous les encodages : voir `results/source_sha256.txt` et `results/validation.json`.

## 2. Les quatre paliers H.264

| Fichier | Résolution | Débit vidéo cible | Encodeur |
|---|---|---|---|
| `h264_1080p_6000k.mp4` | 1920 × 1080 | 6 Mbit/s | libx264, preset medium |
| `h264_1080p_3000k.mp4` | 1920 × 1080 | 3 Mbit/s | libx264, preset medium |
| `h264_720p_1500k.mp4` | 1280 × 720 | 1,5 Mbit/s | libx264, preset medium |
| `h264_480p_800k.mp4` | 854 × 480 | 0,8 Mbit/s | libx264, preset medium |

Chaque palier utilise un encodage VBR en **deux passes** pour approcher le débit moyen demandé. Le plafond VBV vaut deux fois la cible, avec un tampon de la même valeur numérique en kbit. Les images clés sont espacées d'au plus 50 images, soit 2 s à 25 images/s. La cadence source est conservée. Le redimensionnement utilise Lanczos, le format de pixels reste `yuv420p` et les pixels de sortie sont carrés. La largeur 854 est la largeur paire habituelle pour une vidéo 480p proche de 16:9 ; son rapport diffère très légèrement du 16:9 exact.

Le script crée les dossiers nécessaires. Pour exécuter les exemples manuellement sur macOS/Linux, créer d’abord les dossiers avec `mkdir -p .passes encodes results`.

Exemple pour le palier 720p :

```sh
ffmpeg -y -i source/trailer_1080p.mov -map 0:v:0 -an \
  -vf "scale=1280:720:flags=lanczos,setsar=1,format=yuv420p" \
  -c:v libx264 -preset medium -threads 4 -b:v 1500k \
  -maxrate 3000k -bufsize 3000k -g 50 -pass 1 \
  -passlogfile .passes/h264_720p_1500k -f null /dev/null

ffmpeg -y -i source/trailer_1080p.mov -map 0:v:0 -an \
  -vf "scale=1280:720:flags=lanczos,setsar=1,format=yuv420p" \
  -c:v libx264 -preset medium -threads 4 -b:v 1500k \
  -maxrate 3000k -bufsize 3000k -g 50 -pass 2 \
  -passlogfile .passes/h264_720p_1500k \
  -movflags +faststart encodes/h264_720p_1500k.mp4
```

Les quatre paliers sont construits directement à partir de l'original : aucune version n'est réencodée à partir d'une autre version déjà dégradée. L'audio est omis dans les cinq sorties pour isoler le coût et la qualité de la vidéo ; il reste présent dans l'original.

## 3. Le fichier AV1

L'encodage AV1 utilise **SVT-AV1**, en 1920 × 1080, avec une cible de **2 Mbit/s**, le preset 6 et deux passes VBR. Il conserve les mêmes images, la même cadence et le même format de pixels que les paliers H.264.

```sh
ffmpeg -y -i source/trailer_1080p.mov -map 0:v:0 -an \
  -vf "scale=1920:1080:flags=lanczos,setsar=1,format=yuv420p" \
  -c:v libsvtav1 -preset 6 -svtav1-params lp=4:undershoot-pct=0 \
  -b:v 2000k -g 50 -pass 1 -passlogfile .passes/av1_1080p_2000k \
  -f null /dev/null

ffmpeg -y -i source/trailer_1080p.mov -map 0:v:0 -an \
  -vf "scale=1920:1080:flags=lanczos,setsar=1,format=yuv420p" \
  -c:v libsvtav1 -preset 6 -svtav1-params lp=4:undershoot-pct=0 \
  -b:v 2000k -g 50 -pass 2 -passlogfile .passes/av1_1080p_2000k \
  -movflags +faststart encodes/av1_1080p_2000k.mp4
```

Le réglage `undershoot-pct=0` limite la tolérance de sous-débit du contrôle VBR. Il faut une version récente de FFmpeg dont libsvtav1 prend en charge les deux passes.

Les débits sont des **cibles moyennes**, pas des garanties de débit constant. Le tableau indique séparément la cible et le débit effectivement produit.

## 4. VMAF et PSNR

Pour chaque sortie, `libvmaf` compare les images décodées de la version encodée avec celles de l'original. Les paramètres sont identiques pour les cinq mesures :

- Modèle explicitement fixé à `vmaf_v0.6.1`.
- Fonction PSNR activée avec `feature=name=psnr`.
- Les sorties 720p et 480p sont agrandies en 1920 × 1080 avec un filtre bicubique avant comparaison. Cela mesure aussi la perte liée à leur résolution lorsqu'elles sont affichées en 1080p.
- Les deux entrées utilisent la même base de temps et commencent à zéro.
- Toutes les 812 images sont évaluées : `n_subsample=1`.
- La répétition de la dernière image est désactivée. Le script contrôle les nombres d'images, les durées, les cadences et le nombre d'images effectivement mesurées.

Exemple de commande :

```sh
ffmpeg -i encodes/h264_720p_1500k.mp4 -i source/trailer_1080p.mov \
  -lavfi "[0:v]scale=1920:1080:flags=bicubic,setsar=1,format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[d];[1:v]setsar=1,format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[r];[d][r]libvmaf=model=version=vmaf_v0.6.1:feature=name=psnr:n_threads=4:n_subsample=1:log_fmt=json:log_path=results/h264_720p_1500k_vmaf.json:shortest=1:repeatlast=0" \
  -an -f null /dev/null
```

Le VMAF présenté est la moyenne des scores par image. Le **PSNR-Y** présenté est la moyenne arithmétique des PSNR de luminance par image fournie dans `pooled_metrics.psnr_y.mean` par libvmaf ; ce n'est pas un PSNR global recalculé à partir de la MSE de tout le film. Les PSNR Cb et Cr sont aussi conservés dans le CSV et les journaux JSON.

Le débit vidéo réel est calculé avec la somme des tailles des paquets vidéo obtenues par ffprobe : `8 × octets vidéo / durée vidéo / 1000`, en kbit/s décimaux. La taille du fichier est exprimée en Mo décimaux et inclut le conteneur MP4.

## 5. Résultats mesurés

| Fichier | Résolution | Cible (kbit/s) | Débit vidéo (kbit/s) | Taille (Mo) | VMAF | PSNR-Y (dB) |
|---|---:|---:|---:|---:|---:|---:|
| h264_1080p_6000k.mp4 | 1920×1080 | 6000 | 5868.8 | 23.84 | 97.540 | 55.588 |
| h264_1080p_3000k.mp4 | 1920×1080 | 3000 | 3001.0 | 12.19 | 96.153 | 52.141 |
| h264_720p_1500k.mp4 | 1280×720 | 1500 | 1500.0 | 6.10 | 91.582 | 45.028 |
| h264_480p_800k.mp4 | 854×480 | 800 | 794.5 | 3.24 | 83.745 | 41.615 |
| av1_1080p_2000k.mp4 | 1920×1080 | 2000 | 1990.2 | 8.09 | 96.392 | 51.907 |

![Courbe débit vidéo / VMAF](results/rate_vs_vmaf.png)

Les quatre points H.264 sont reliés pour faciliter la lecture de la gamme. Le point AV1 est présenté séparément : il ne constitue pas une seconde courbe avec un seul essai.

### Interprétation

- **H.264 : rendement décroissant en haut de gamme.** Passer de 3.001 à 5.869 Mbit/s augmente le débit de 95.6 %, pour un gain de seulement 1.387 point de VMAF. La taille passe de 12.19 à 23.84 Mo.
- **La baisse de résolution est visible dans les mesures.** Le 720p obtient 91.582 de VMAF et le 480p 83.745, soit un écart de 7.837 points lors de l'affichage en 1080p.
- **AV1 présente un bon compromis sur cet échantillon.** À 1.990 Mbit/s, son VMAF atteint 96.392, contre 96.153 pour le H.264 1080p à 3.001 Mbit/s. Cela représente 33.7 % de débit en moins et 0.239 point de VMAF en plus pour ces deux fichiers précis ; ce n'est pas une estimation universelle de gain à qualité égale.
- **VMAF et PSNR ne classent pas exactement les deux codecs de la même façon.** Malgré son VMAF légèrement supérieur au H.264 3 Mbit/s, l'AV1 a un PSNR-Y de 51.907 dB contre 52.141 dB. VMAF et PSNR évaluent des propriétés différentes : leur classement peut diverger.
- **Les cibles de débit sont respectées de près.** Les cinq débits vidéo réels se situent à moins de 2.19 % de leur cible. L'AV1 atteint 1990.2 kbit/s pour une cible de 2 000 kbit/s. Les valeurs sont mesurées à partir des paquets vidéo et non de la taille globale du fichier source.

### Limites

Ces résultats concernent cette bande-annonce d'animation de 32,48 s, avec ses changements de plans, ses textes et ses images sombres. Ils ne permettent pas de conclure pour tous les films. La référence est elle-même un fichier H.264 compressé : les scores mesurent la fidélité à cette référence, pas à un master non compressé.

Les presets, les encodeurs et les modes de contrôle de débit diffèrent. Les deux codecs utilisent deux passes VBR, mais seuls les paliers H.264 ont un plafond VBV explicite. Les temps observés dans les journaux ne constituent pas une comparaison contrôlée des performances des codecs. Il n'y a pas de palier H.264 1080p à 2 Mbit/s : on ne peut donc pas affirmer un gain de codec à débit et résolution strictement égaux. Une mesure VMAF/PSNR ne remplace pas un visionnage subjectif.

## Reproduire le projet

Prérequis : Python 3.11 ou ultérieur, FFmpeg et ffprobe, avec les fonctionnalités `libx264`, `libsvtav1` et `libvmaf`. Les binaires de FFmpeg utilisés ici proviennent de [Martin Riedl](https://ffmpeg.martin-riedl.de/) pour macOS Apple Silicon. Leurs liens précis et empreintes de téléchargement sont conservés dans `logs/toolchain_downloads.json`, et leurs versions dans `logs/`. Aucun binaire n'est inclus dans le dépôt Git.

Depuis la racine du projet :

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/run.py
```

Si les outils ne sont pas dans le PATH :

```sh
python scripts/run.py --ffmpeg /chemin/vers/ffmpeg --ffprobe /chemin/vers/ffprobe
```

Sur Windows, activer l'environnement avec `.venv\Scripts\activate` ; le script Python adapte automatiquement le périphérique nul. Les exemples de commandes manuelles ci-dessus utilisent `/dev/null` pour macOS/Linux ; Windows utilise `NUL`.

Le script télécharge l'original seulement s'il est absent, inspecte la source, exécute les encodages manquants et refait les mesures. `--force` réencode aussi les sorties existantes. Pour une nouvelle exécution complète, supprimer les cinq MP4 ou utiliser `--force`. Pour regénérer uniquement le tableau et les figures depuis le CSV : `python scripts/plot.py`.

## Fichiers et commit

| Emplacement | Contenu |
|---|---|
| `source/` | Original intact et attribution |
| `encodes/` | Les cinq MP4 effectivement produits |
| `scripts/run.py` | Téléchargement, inspection, encodages, mesures et contrôles |
| `scripts/plot.py` | Tableau Markdown et courbes PNG/SVG à partir du CSV |
| `results/results.csv` | Tableau détaillé des mesures |
| `results/results.md` | Tableau lisible |
| `results/*_vmaf.json` | Scores et caractéristiques pour chaque image |
| `results/*_probe.json` | Inspection de chaque fichier |
| `results/validation.json` | Résultat des contrôles de cohérence |
| `logs/` | Versions des outils, commandes exactes et journaux FFmpeg |
| `VERIFICATION_EXEMPLE.md` | Vérification distincte du dépôt d'exemple |

Un dépôt Git local accompagne le projet. Les scripts, résultats, courbes et journaux sont versionnés. Les fichiers vidéo sont exclus de Git pour éviter un dépôt volumineux ; ils sont présents dans le dossier livré et dans l'archive complète. Le script permet de les regénérer. Rien n'est publié automatiquement sur GitHub.

## Références techniques

- [Documentation ffprobe](https://ffmpeg.org/ffprobe.html).
- [Documentation FFmpeg : filtre libvmaf](https://ffmpeg.org/ffmpeg-filters.html#libvmaf).
- [Netflix VMAF : projet officiel](https://github.com/Netflix/vmaf).
- [SVT-AV1 : paramètres officiels du contrôle de débit](https://gitlab.com/AOMediaCodec/SVT-AV1/-/blob/master/Docs/Parameters.md).
- [Source officielle de la bande-annonce](https://download.blender.org/peach/trailer/).

Projet réalisé à partir des exigences du Lab 2 ; le dépôt d'exemple a servi à vérifier le périmètre, sans réutiliser ses mesures.
