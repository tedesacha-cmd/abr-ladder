# Vérification du dépôt d'exemple

Source examinée : [nakzskea/abr-ladder](https://github.com/nakzskea/abr-ladder), branche `master`, consultée le 10 décembre 2026. Vérification du README, de `run.ps1`, de la structure du dépôt et du tableau `results.csv` ; les calculs du collègue n'ont pas été réexécutés sur sa source.

## Correspondance avec les consignes

| Exigence | Ce qui est présent | Appréciation |
|---|---|---|
| Inspecter codec, résolution, fps, débit | Commande ffprobe, fichier `probe.txt`, propriétés dans le README | Conforme dans son principe |
| Quatre versions H.264 | 1080p 6 et 3 Mbit/s ; 720p 1,5 ; 480p 0,8 | Cibles conformes |
| Une version AV1 | libsvtav1, 1080p, cible 2 Mbit/s | Conforme dans son principe |
| VMAF et PSNR avec libvmaf | `feature=name=psnr`, résultats VMAF et PSNR-Y | Méthode adaptée |
| Courbe, tableau, README et commit | Ces fichiers sont visibles dans le dépôt GitHub | Livrables présents |

## Points à bien comprendre

1. **Ce n'est pas forcément faux.** La structure de son travail répond globalement aux cinq étapes. Les nombres du CSV correspondent à ceux affichés dans son README.
2. **Il utilise un extrait de 20 secondes**, de 60 s à 80 s, alors que le fichier original est plus long. Ce choix est indiqué dans son README. Les consignes visibles ne fixent pas la durée, mais l'acceptation d'un extrait dépend de ce qui a été demandé en cours. Notre projet utilise toute la bande-annonce officielle sélectionnée comme échantillon.
3. **La mise à l'échelle pour la mesure est correcte dans son principe.** Il agrandit les petites versions en 1080p avant de les comparer à sa référence, et remet leurs horodatages à zéro.
4. **PSNR-Y désigne la luminance.** La moyenne du PSNR-Y de libvmaf n'est pas un PSNR global combinant les trois composantes. Il faut nommer précisément la mesure, comme dans son tableau.
5. **Les débits mesurés peuvent différer des cibles.** Son AV1 est à 1 790 kbit/s pour une cible de 2 000, soit environ −10,5 %. Le H.264 à 6 Mbit/s est à 5 651 kbit/s, soit environ −5,8 %. Le README explique ces différences. Cela ne suffit pas à invalider le travail.
6. **Les modes d'encodage diffèrent.** Ses H.264 sont plafonnés au débit cible avec VBV ; son AV1 est en VBR sans ce plafond. Cette limite est bien signalée dans son analyse.
7. **Les résultats ne sont pas vérifiables image par image à partir des seuls fichiers publiés.** L'arborescence consultée ne contient ni sorties encodées ni journaux JSON VMAF. Le script permet une reproduction si l'on récupère exactement la source et les outils nécessaires, mais la lecture du tableau ne prouve pas l'exécution ni les scores.
8. **La référence est déjà compressée**, avec environ 3 Mbit/s de vidéo selon son ffprobe. Réencoder cette référence à 6 Mbit/s ne retrouve pas les détails déjà perdus avant le TP. Les scores représentent la fidélité au fichier source choisi.
9. **Pas de comparaison à égalité stricte de débit et de résolution.** Ses observations AV1/H.264 sont utiles pour ces cinq points, mais elles ne prouvent pas à elles seules un pourcentage universel d'économie de débit à qualité égale. Son README reconnaît cette limite.

## Conclusion

Le dépôt constitue un exemple globalement cohérent, avec des limites explicitement reconnues. Il n'y a pas de preuve suffisante pour déclarer ses scores faux, ni pour les certifier sans reproduire les calculs. Le projet livré ici conserve ses propres journaux, les nombres d'images contrôlés et les résultats effectivement recalculés sur une source différente.
