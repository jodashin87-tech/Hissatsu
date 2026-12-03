# Hissatsu Gothic 1.5 — Waifu Rewards

Base originale Hissatsu Waifu Gothic 1.4.1 UI Fix + BE7, senza modifiche alla logica degli ingressi, alla leva, ai margini o ai limiti posizione.

## Nuove funzioni
- 10 waifu dalle 3 immagini fornite: Valeria, Nexia, Mirelle, Elys, Seraphine, Aerin, Kagura, Liryen, Zara e Ishtar
- Scelta casuale equilibrata alla reale apertura di ogni operazione, evitando ripetizioni tra posizioni aperte finché possibile
- Squadra > Collezione: zero vittorie = ?, una vittoria (PNL netto >0) = sagoma nera, due vittorie = wallpaper completo e pulsante Scarica
- Persistenza privata locale e deduplicazione dei trade chiusi anche dopo riavvii
- Nuova barra decorata da waifu e tre espressioni; prezzi, percentuali e SL/TP restano valori veri
- Download senza permessi invasivi: MediaStore per Android 10+, selezione destinazione per Android 8/9

## Compilazione automatica APK sul ramo GitHub

1. Scarica lo ZIP Hissatsu_Waifu_Gothic_1.5_Rewards_sorgenti.zip allegato alla risposta ChatGPT
2. Apri https://github.com/jodashin87-tech/Hissatsu/upload/feature/waifu-rewards-gothic1.5
3. Carica lo ZIP nella radice di questo ramo e fai commit
4. Apri https://github.com/jodashin87-tech/Hissatsu/actions/workflows/build.yml; il workflow eseguirà i test Kotlin e la compilazione Android
5. Scarica l'artefatto Hissatsu-Gothic-Waifu-Rewards-1.5-APK, estrai app-debug.apk e installa

Il workflow fallirà se mancano le 10 immagini premium, la collezione o il motore BE7: niente APK con grafica incompleta.

Sicurezza: la compilazione e i test Kotlin non provano il corretto comportamento degli ordini reali; verificare prima in Paper e su testnet.
