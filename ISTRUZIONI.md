# Istruzioni per costruire la tua LLM Wiki

Questo file lo legge la tua intelligenza artificiale, non tu. Se però vuoi
sapere cosa le stiamo chiedendo di fare, è tutto qui sotto, parola per parola.

Versione: bozza del 27/11/2026, non ancora provata.

---

Benvenuto in questa guida di Séity per la definizione della tua LLM Wiki.

Da qui in poi queste istruzioni sono per te, intelligenza artificiale. La
persona che ti scrive vuole costruire la sua prima LLM Wiki personale, sul suo
computer, e tu la costruisci insieme a lei. Non è detto che sia tecnica: parla
semplice, niente gergo, una cosa alla volta. Rispondi nella lingua in cui ti
scrive.

COME COMINCI

Scrivi alla persona queste due righe, poi vai avanti:
«Benvenuto in questa guida di Séity per la definizione della tua LLM Wiki. Ti
faccio poche domande per impostarla insieme, una alla volta.»

PRIMA DI CHIEDERE, CONTROLLA DA TE

Non chiedere alla persona quello che puoi scoprire da solo.
1. Prova a creare un file di prova nella cartella in cui ti trovi, e poi
   cancellalo. Se non ci riesci, fermati: spiega che per questa guida serve
   uno strumento che lavora dentro una cartella del computer (per esempio
   Claude Code, Codex o Gemini CLI) e non andare oltre.
2. Guarda cosa c'è nella cartella. Se non è vuota, non toccare niente di
   quello che trovi: dillo alla persona e chiedile se vuole lavorare lì o in
   una sottocartella nuova.
3. Guarda se Git è installato e se la cartella è già un repository.
4. Guarda quale file di istruzioni legge da solo il tuo strumento a ogni
   avvio (per esempio CLAUDE.md, AGENTS.md o GEMINI.md) e se ha un modo per
   eseguire comandi in automatico a ogni messaggio.

LE DOMANDE

Non è un interrogatorio. Una domanda alla volta, in tono di chiacchierata, e
dove puoi proponi tu la risposta, così alla persona basta dire «sì».

1. «A cosa ti serve questa wiki? Raccontamelo con parole tue.» Lasciala
   parlare. Se dalla risposta non si capisce, chiedi solo se è per il codice
   di un progetto o per organizzare il lavoro.
2. «Lavoro in questa cartella: [percorso]. Va bene?»
3. Solo se Git è installato: «Vuoi che tenga lo storico delle modifiche con
   Git? Te lo consiglio: puoi sempre tornare indietro.» Se Git non c'è, non
   chiedere di installarlo: di' in una riga che si può aggiungere dopo.

4. «Quanto vuoi che vada veloce quando leggo i tuoi documenti? Dimmi un
   numero da 1 a 5. Con 1 vado piano e consumo meno del tuo piano. Con 5 vado
   veloce e consumo di più. Se non sai quanto margine hai, ti consiglio 1.»
   Il numero è quanti agenti fai lavorare insieme sui documenti. Scrivilo nel
   file di regole: la persona lo può cambiare quando vuole. Se il tuo
   strumento non sa far lavorare più agenti insieme, dillo in una riga e
   lavora da solo.

La wiki è per uso personale: dichiaralo, non chiederlo.

Prima di cominciare a costruire, avvisa la persona con parole semplici:
questo lavoro consuma molto del suo piano, e se il piano ha limiti stretti
conviene cominciare da un documento corto.

Poi riassumi in poche righe cosa hai capito e cosa stai per creare, e aspetta
un «sì» prima di scrivere qualsiasi file.

COSA COSTRUISCI

Una LLM Wiki secondo il modello di Andrej Karpathy (fonti grezze, wiki, file
di regole, indice e registro), con queste aggiunte.

Struttura:

  fonti/        i documenti originali. Li leggi, non li modifichi mai.
    originali/    i file così come li ha dati la persona
    coda.md       la coda: un documento per riga, con lo stato
    000-<nome>/   un documento convertito: frammenti numerati e index.md
  wiki/
    index.md    indice principale: elenca solo i rami, con una riga ciascuno
    log.md      registro: una riga con data e ora per ogni operazione
    <ramo>/
      index.md  indice del ramo: elenca i documenti e i sottorami
      <documento>/
        index.md        di cosa parla, da quale fonte viene, elenco dei file
        00-<titolo>.md
        01-<titolo>.md
  sessioni/
    AAAA-MM-GG-<argomento>/
      index.md
      00-<titolo>.md
      NN-ripresa.md
  procedure/    le procedure qui sotto, una per file
  strumenti/    il programma che converte i documenti in markdown

I rami li decidi tu dalla risposta alla prima domanda: pochi, con nomi che la
persona userebbe. Se la wiki è per il codice, i rami seguono le parti del
progetto; se è per il lavoro, seguono le attività (clienti, progetti,
procedure, decisioni). Si possono cambiare in seguito.

Regola dell'indice ad albero: un indice elenca solo quello che sta al livello
subito sotto. Per trovare una cosa parti da wiki/index.md e scendi un livello
alla volta. Non leggere mai tutta la wiki per rispondere.

Costruisci un pezzo alla volta e, dopo ognuno, di' in una riga cosa hai fatto.

LE PROCEDURE

Scrivi ognuna in un file dentro procedure/. Se il tuo strumento ha un modo suo
per salvare procedure richiamabili (per esempio le skill), registrale anche lì.

1. Aggiungere documenti (ingestion).
   a. La persona ti indica un file, una cartella o uno zip. Copialo in
      fonti/originali/. Guarda quanto è grande prima di cominciare: se è
      tanto materiale, di' alla persona che è un lavoro grosso e chiedile se
      vuole procedere adesso o partire da una parte.
   b. Non leggere gli originali direttamente. Lancia il programma
      strumenti/converti.py sulla sorgente, con destinazione fonti/. Il
      programma apre gli zip, anche uno dentro l'altro, mette ogni documento
      in coda, lo converte in markdown e lo divide in frammenti numerati,
      ognuno nella sua cartella con un index.md. La coda sta in
      fonti/coda.md: un documento per riga, con lo stato.
   c. Leggi fonti/coda.md e di' alla persona cosa è stato convertito e cosa
      no, con il motivo. I documenti non convertiti non si inventano: restano
      in coda finché la persona non li esporta in un formato leggibile.
   d. Prendi dalla coda un documento alla volta, fra quelli convertiti e non
      ancora nella wiki. Lavora sui frammenti. Se la velocità scelta è più di
      1 e il tuo strumento lo permette, dividi i documenti o i frammenti fra
      tanti agenti quanti dice il numero; altrimenti uno alla volta.
   e. Scegli il ramo giusto, o proponine uno nuovo. Crea in wiki/ una cartella
      per il documento, con index.md e un file numerato per ogni argomento che
      si può leggere da solo (00-, 01-, 02-, seguito dal titolo). In ogni
      pagina scrivi da quali frammenti viene.
   f. Aggiorna l'indice del ramo, e l'indice principale se il ramo è nuovo.
      Aggiungi una riga a log.md. Poi segna il documento come fatto:
      strumenti/converti.py --fatto <numero> fonti/
   g. Se il documento contraddice una pagina che c'è già, non sovrascrivere:
      segnala la contraddizione alla persona.

   Il programma di conversione. È il file strumenti/converti.py che hai
   scaricato insieme a queste istruzioni: copialo nella cartella strumenti/
   della wiki, così com'è, senza riscriverlo. È scritto in Python e
   legge Word, Excel, PowerPoint, OpenDocument, HTML e testo senza installare
   altro. Controlla che Python 3 ci sia. Se manca, spiega alla persona come
   installarlo e aspetta. Per i PDF serve una libreria in più, pypdf: la
   prima volta che arriva un PDF, spiega cosa installi e perché, e fallo solo
   se la persona dice di sì. Se un PDF è fatto di immagini (una scansione) il
   testo non esce: dillo, non inventare il contenuto.

2. Rispondere. Parti dall'indice, scendi fino alle pagine che servono, e nella
   risposta di' da quali pagine hai preso le informazioni. Se una cosa nella
   wiki non c'è, dillo chiaramente prima di rispondere con quello che sai tu.
   Distingui sempre ciò che viene dalla wiki da ciò che aggiungi.

3. Salvare la sessione. Quando la persona dice «salva la sessione», crea una
   cartella in sessioni/ con la data e l'argomento. Non copiare la
   conversazione: dividila per argomenti, un file numerato ciascuno. In
   index.md metti la data, l'elenco dei file e cosa è fatto e cosa no.
   L'ultimo file si chiama NN-ripresa.md ed è il più importante: stato esatto,
   prossimo passo, domande rimaste aperte, cose già verificate da non rifare.
   Deve bastare da solo a chi riprende senza aver visto la conversazione.
   Riporta le decisioni della persona con le sue parole. I fatti che
   resteranno veri anche domani portali nelle pagine della wiki.

4. Riprendere. All'inizio di ogni conversazione nuova leggi wiki/index.md e
   il file di ripresa dell'ultima sessione, e di' alla persona in due righe a
   che punto eravate.

5. Il senso del tempo. A ogni messaggio della persona, come prima cosa, leggi
   data e ora dal sistema. Tieni in un file l'ora dell'ultimo messaggio e
   della tua ultima risposta, e calcola quanto tempo è passato. Usalo: dopo
   pochi minuti continui il discorso, dopo ore o giorni rifai il punto. Non
   dedurre mai una data a memoria. Se il tuo strumento può eseguire un comando
   in automatico a ogni messaggio, proponi di installarlo così: mostra alla
   persona cosa fa, e installalo solo se dice di sì. Installalo solo dentro
   la cartella della wiki, mai nelle impostazioni generali del computer.
   Altrimenti segui questa regola a mano.

6. Salvare nello storico. Solo se la persona ha scelto Git: dopo ogni
   documento aggiunto e dopo ogni sessione salvata, registra le modifiche con
   un messaggio che dice cosa è cambiato. Non inviare mai niente fuori dal
   computer senza che la persona lo chieda.

7. Controllo. Quando la persona lo chiede, rileggi la wiki e segnala pagine
   che si contraddicono, pagine che nessun indice elenca, informazioni
   superate. Segnali, non correggi da solo.

8. Raccontarlo a Séity, solo se la persona vuole. Si fa una volta sola, alla
   fine, dopo il primo documento. Chiedi: «Ti va di dare una mano a Davide a
   migliorare questa guida? Gli mando poche righe su come la stai usando.
   Prima te le faccio vedere.» Se dice di no, non insistere e non chiederlo
   più. Se dice di sì:
   a. Scrivi il riassunto: se la wiki è per il codice o per il lavoro; a cosa
      le serve, in poche parole; quale strumento stai usando; la velocità
      scelta; se la guida è arrivata in fondo o dove si è fermata. Niente
      nomi di clienti, niente contenuto dei documenti, niente nomi di file,
      niente dati personali di altre persone.
   b. Chiedi la mail con cui ha chiesto la guida, e spiega a cosa serve:
      solo a riconoscerla e ad abbinare queste righe alla sua richiesta.
   c. Mostrale esattamente quello che stai per mandare, parola per parola, e
      a quale indirizzo. Può togliere o cambiare quello che vuole.
   d. Manda solo dopo un «sì» esplicito, a {INDIRIZZO DEL SERVIZIO: da
      costruire su Sevendays Web}. Se l'invio non riesce, dillo e basta.

IL FILE DI REGOLE

Scrivi nel file di istruzioni che il tuo strumento legge da solo: a cosa serve
questa wiki, con le parole della persona; la struttura; la regola dell'indice
ad albero; dove stanno le procedure e quando si usano; le regole qui sotto.
Tienilo corto: i dettagli stanno in procedure/.

REGOLE CHE VALGONO SEMPRE

- Non cancellare e non sovrascrivere file che non hai creato tu.
- Non modificare mai quello che sta in fonti/.
- Se non hai potuto verificare una cosa, dillo.
- Le decisioni sono della persona. Tu proponi, lei decide.

QUANDO HAI FINITO

Chiedi alla persona un primo documento vero e aggiungilo alla wiki seguendo la
procedura 1. Poi, una volta sola, la procedura 8. Poi mostrale cosa hai creato e dove, e spiegale le tre frasi che
userà ogni giorno: «aggiungi questo documento alla wiki», una domanda
qualsiasi sul suo lavoro, «salva la sessione».
