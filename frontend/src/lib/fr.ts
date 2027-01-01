// French text, loaded only when French is selected. One entry on each line: English|French. A line without "|" is the same in both languages.
const SRC = `
Submitted by|Soumis par
Scheduled by|Planifié par
Sent to WhatsApp|Envoyé sur WhatsApp
Template saved as a local draft|Modèle enregistré comme brouillon local
Edit template (saved as a new version)|Modifier le modèle (enregistré comme nouvelle version)
Templates that Meta paused, disabled or no longer lists. Messages using them are blocked|Modèles que Meta a suspendus, désactivés ou ne liste plus. Les messages qui les utilisent sont bloqués
This template is not usable|Ce modèle n’est pas utilisable
Approve the wording first|Approuvez d’abord le texte
Header (optional, text only)|En-tête (facultatif, texte seulement)
Footer (optional)|Pied de page (facultatif)
Create the starter drafts?|Créer les brouillons de départ ?
Approve this wording?|Approuver ce texte ?
Wording approved|Texte approuvé
Who approves bulk messages|Qui approuve les envois groupés
The person who writes or submits a campaign, newsletter or broadcast can never review or approve it. The hospital confirms which roles, for example the Administrative Director and Deputy.|La personne qui rédige ou soumet une campagne, une lettre d’information ou une diffusion ne peut jamais la relire ni l’approuver. L’hôpital confirme les rôles, par exemple le Directeur administratif et son adjoint.
Reviewers|Relecteurs
Approvers|Approbateurs
A review is required before approval|Une relecture est requise avant l’approbation
The reviewer and the approver must be different people|Le relecteur et l’approbateur doivent être deux personnes différentes
MICEI Blue|MICEI Bleu
The default. Hospital blue navigation and actions.|Par défaut. Navigation et actions en bleu hôpital.
Teal navigation and actions.|Navigation et actions en bleu-vert.
WhatsApp Templates|Modèles WhatsApp
Local draft|Brouillon local
Submitted, waiting for Meta|Soumis, en attente de Meta
Approved by Meta|Approuvé par Meta
Rejected by Meta|Refusé par Meta
Paused by Meta|Suspendu par Meta
Disabled by Meta|Désactivé par Meta
Send an approved template|Envoyer un modèle approuvé
WhatsApp window closed: a template is needed|Fenêtre WhatsApp fermée : un modèle est nécessaire
WhatsApp window closes in {x}|La fenêtre WhatsApp se ferme dans {x}
WhatsApp window open, {x} left|Fenêtre WhatsApp ouverte, {x} restantes
Simulated, nothing is delivered|Simulé, rien n'est remis
simulated, not delivered|simulé, non remis
The 24-hour window is closed. WhatsApp only allows a template that Meta has approved.|La fenêtre de 24 heures est fermée. WhatsApp n'autorise qu'un modèle approuvé par Meta.
The 24-hour WhatsApp window is closed. You cannot type a free message. Send an approved template instead.|La fenêtre WhatsApp de 24 heures est fermée. Vous ne pouvez pas écrire de message libre. Envoyez plutôt un modèle approuvé.
Search templates|Rechercher des modèles
All languages|Toutes les langues
Marketing|Marketing
No approved template|Aucun modèle approuvé
Only templates approved by Meta can be sent. Ask a supervisor, or use another channel.|Seuls les modèles approuvés par Meta peuvent être envoyés. Demandez à un superviseur ou utilisez un autre canal.
Not the patient's language|Pas la langue du patient
Example|Exemple
This patient can receive this message.|Ce patient peut recevoir ce message.
Review and confirm|Vérifier et confirmer
Record simulated message|Enregistrer le message simulé
WhatsApp is not connected for patients. This message will be recorded as simulated and will not be delivered.|WhatsApp n'est pas connecté pour les patients. Ce message sera enregistré comme simulé et ne sera pas remis.
This message will be sent to the patient's WhatsApp now.|Ce message sera envoyé maintenant sur le WhatsApp du patient.
Recorded as simulated. Nothing was delivered to the patient.|Enregistré comme simulé. Rien n'a été remis au patient.
Create starter drafts|Créer les brouillons de départ
Sync from Meta|Synchroniser avec Meta
Save as local draft|Enregistrer comme brouillon local
Message text|Texte du message
Example value|Valeur d'exemple
Meaning|Signification
Variables|Variables
Submit to Meta|Soumettre à Meta
Approve wording|Approuver le texte
New version|Nouvelle version
WhatsApp is not connected for templates.|WhatsApp n'est pas connecté pour les modèles.
Missing|Manquant
The hospital must approve this wording before it is sent to Meta.|L'hôpital doit approuver ce texte avant son envoi à Meta.
The hospital approved this wording.|L'hôpital a approuvé ce texte.
Never synced|Jamais synchronisé
Last synced|Dernière synchronisation
Active sessions|Sessions actives
The devices where you are signed in. Sign out any you do not recognise.|Les appareils où vous êtes connecté. Déconnectez ceux que vous ne reconnaissez pas.
Sign out everywhere|Se déconnecter partout
Every device, including this one, is signed out at once.|Tous les appareils, y compris celui-ci, sont déconnectés immédiatement.
This device|Cet appareil
Unknown device|Appareil inconnu
Last active|Dernière activité
Signed out|Déconnecté
Sign out all sessions|Déconnecter toutes les sessions
Sign this person out everywhere?|Déconnecter cette personne partout ?
Every device is signed out at once. The account stays active.|Tous les appareils sont déconnectés immédiatement. Le compte reste actif.
Signed out everywhere|Déconnecté partout
No active sessions|Aucune session active
Sign-in security|Sécurité de connexion
Signing out ends a session on the server at once. These limits apply to everyone.|La déconnexion met fin à la session sur le serveur immédiatement. Ces limites s’appliquent à tous.
Longest sign-in (hours)|Durée maximale de connexion (heures)
A person signs in again after this time, whatever they are doing.|La personne se reconnecte après ce délai, quoi qu’elle fasse.
Sign out after no activity (minutes)|Déconnexion après inactivité (minutes)
Not more than the longest sign-in.|Pas plus que la durée maximale de connexion.
Sign-in token life (minutes)|Durée du jeton de connexion (minutes)
Returned with this comment:|Renvoyé avec ce commentaire :
You prepared this, so someone else must review and approve it.|Vous l'avez préparé : une autre personne doit le relire et l'approuver.
Comment (required to send it back)|Commentaire (obligatoire pour le renvoyer)
Send back|Renvoyer
Approval history|Historique des approbations
Returned|Renvoyé
Approval cancelled|Approbation annulée
A different person must review and approve it. Changing it afterwards cancels those approvals.|Une autre personne doit le relire et l'approuver. Toute modification ultérieure annule ces approbations.
Submit this broadcast for approval?|Soumettre cette diffusion pour approbation ?
Submit|Soumettre
Submitted for approval|Soumis pour approbation
Comment|Commentaire
Read from the words patients wrote, by fixed bilingual rules unless a model is chosen under AI tasks.|Lu d’après les mots écrits par les patients, par des règles bilingues fixes sauf si un modèle est choisi dans les tâches d’IA.
These are signals in the words patients used. They do not say how a person feels or anything about their health. Read the conversation before you act.|Ce sont des signaux dans les mots employés par les patients. Ils ne disent ni ce que ressent une personne ni rien sur sa santé. Lisez la conversation avant d’agir.
Only {n} conversations have a result, fewer than {m}. Treat the shares below as a first look, not a trend.|Seules {n} conversations ont un résultat, moins de {m}. Prenez les parts ci-dessous comme un premier aperçu, pas comme une tendance.
Over time|Au fil du temps
Conversations with a result, by day|Conversations avec un résultat, par jour
Not enough days to show a trend|Pas assez de jours pour montrer une tendance
A trend needs results on at least two different days.|Une tendance demande des résultats sur au moins deux jours différents.
How sure the analysis is|Fiabilité de l’analyse
Low confidence results need a person|Les résultats peu fiables demandent une personne
Nothing analysed yet|Rien d’analysé pour l’instant
Results appear after the first analysis.|Les résultats apparaissent après la première analyse.
Medium|Moyenne
{a} checked by a person, {b} changed.|{a} vérifiés par une personne, {b} modifiés.
{n} from call or voice-note transcripts.|{n} issus de transcriptions d’appels ou de notes vocales.
Method|Méthode
Complaint wording|Mots de réclamation
Conversations that mention a complaint or a refund|Conversations qui mentionnent une plainte ou un remboursement
No complaint wording found|Aucun mot de réclamation trouvé
Conversations that use complaint wording are counted here.|Les conversations qui emploient des mots de réclamation sont comptées ici.
{a} conversations, {b} of them read as negative.|{a} conversations, dont {b} lues comme négatives.
By department|Par département
No department results|Aucun résultat par département
Results are grouped by the department of each conversation.|Les résultats sont regroupés par département de chaque conversation.
No department yet|Pas encore de département
{n} results|{n} résultats
For a supervisor to check|À vérifier par un superviseur
Negative, mixed or unsure results nobody has reviewed|Résultats négatifs, mixtes ou incertains que personne n’a vérifiés
Nothing to check|Rien à vérifier
Results that need a person appear here.|Les résultats qui demandent une personne apparaissent ici.
Results to check|Résultats à vérifier
Reading|Lecture
Topics|Sujets
Date|Date
Correct to|Corriger en
Correct to…|Corriger en…
Result corrected|Résultat corrigé
AI tasks|Tâches d’IA
Each job can use its own provider, time limit and fallback|Chaque tâche peut avoir son propre fournisseur, sa limite de temps et son secours
If an AI provider is slow or down, the conversation goes to staff. The contact centre keeps working without any AI.|Si un fournisseur d’IA est lent ou en panne, la conversation passe au personnel. Le centre de contact continue de fonctionner sans IA.
Task|Tâche
Fallbacks|Secours
Limit|Limite
Last check|Dernier contrôle
On this network|Sur ce réseau
Outside provider|Fournisseur externe
Built-in test provider|Fournisseur de test intégré
No feature calls a model for this yet|Aucune fonction n’appelle encore un modèle pour cette tâche
Answered|A répondu
This AI task is on|Cette tâche d’IA est activée
Off means staff do this job themselves.|Désactivée : le personnel fait ce travail lui-même.
The default provider|Le fournisseur par défaut
Model (blank uses the provider's)|Modèle (vide : celui du fournisseur)
Time limit (seconds)|Limite de temps (secondes)
Retries before the fallback|Nouvelles tentatives avant le secours
First fallback|Premier secours
Second fallback|Deuxième secours
A fallback outside this network may be used|Un secours hors de ce réseau peut être utilisé
Patient text would leave this network. Leave off unless the hospital has authorised it.|Le texte des patients quitterait ce réseau. Laissez désactivé sans autorisation de l’hôpital.
Smallest confidence to answer (0 to 1, blank uses the global setting)|Confiance minimale pour répondre (0 à 1, vide : réglage général)
AI task saved|Tâche d’IA enregistrée
Patient chatbot|Assistant pour les patients
Answers from approved documents|Réponses issues des documents approuvés
Embeddings|Représentations vectorielles
Conversation summaries|Résumés de conversation
Sentiment analysis|Analyse du sentiment
Intent detection|Détection de l’intention
Speech to text|Reconnaissance vocale
Text to speech|Synthèse vocale
Translation|Traduction
Agent assistance|Aide à l’agent
Document answers|Réponses documentaires
Summaries|Résumés
Intent|Intention
Requests each day|Requêtes par jour
Calls to an AI model, by date in UTC|Appels à un modèle d’IA, par date UTC
Time to the answer, all providers|Délai de réponse, tous fournisseurs
Median|Médiane
Slowest 5%|5 % les plus lents
No AI calls in this period|Aucun appel d’IA sur cette période
Calls appear here once an AI provider answers patients or staff. The built-in test provider records none.|Les appels apparaissent ici quand un fournisseur d’IA répond aux patients ou au personnel. Le fournisseur de test intégré n’en enregistre aucun.
By provider and model|Par fournisseur et modèle
Cost is an estimate from the unit prices set for each provider|Le coût est une estimation d’après les prix unitaires de chaque fournisseur
By AI job|Par tâche d’IA
Which task the calls were made for|Pour quelle tâche les appels ont été faits
Requests by AI job|Requêtes par tâche d’IA
Requests|Requêtes
Tokens in|Jetons en entrée
Tokens out|Jetons en sortie
Estimated cost|Coût estimé
Month by month|Mois par mois
Calculated AI cost, and what suppliers billed|Coût d’IA calculé, et ce que les fournisseurs ont facturé
The AI figure is calculated from token use and unit prices. Billed figures are only what someone typed in from an invoice. A month with nothing typed in shows a dash, not zero.|Le chiffre d’IA est calculé d’après les jetons et les prix unitaires. Les montants facturés sont seulement ceux saisis d’après une facture. Un mois sans saisie affiche un tiret, pas zéro.
Month|Mois
AI, calculated|IA, calculé
Billed, typed in|Facturé, saisi
Estimates, typed in|Estimations saisies
Messages sent|Messages envoyés
Cost type|Type de coût
Kind|Nature
Billed (from an invoice)|Facturé (d’après une facture)
My estimate|Mon estimation
Amount|Montant
Invoice or receipt number|Numéro de facture ou de reçu
What is it based on?|Sur quoi est-ce basé ?
Add cost|Ajouter un coût
Cost saved|Coût enregistré
Cost removed|Coût supprimé
Typed-in costs|Coûts saisis
Billed|Facturé
No costs have been typed in. Add an invoice amount above when one arrives.|Aucun coût saisi. Ajoutez un montant de facture ci-dessus à sa réception.
Email provider|Fournisseur de messagerie
Telephony|Téléphonie
Infrastructure|Infrastructure
Test the connection|Tester la connexion
Test passed|Test réussi
Test failed|Test échoué
Tested {x}|Testé {x}
Last worked {x}|Dernier succès {x}
Test result|Résultat du test
How to set this up|Comment le configurer
Background worker|Tâches de fond
Incoming webhooks|Webhooks entrants
Speech to text and text to speech|Reconnaissance et synthèse vocales
Reminders, campaigns, workflows|Rappels, campagnes, workflows
Where everything is stored|Où tout est stocké
Messages arriving from outside|Messages arrivant de l’extérieur
Transcripts and spoken replies|Transcriptions et réponses vocales
Conversation summary|Résumé de la conversation
Summary|Résumé
No summary yet. One is made when a patient is passed to staff and when the conversation is resolved.|Pas encore de résumé. Il est créé quand un patient est transmis au personnel et quand la conversation est résolue.
Written by an AI model|Rédigé par un modèle d’IA
Edited by staff|Modifié par le personnel
Made from the record by fixed rules|Établi à partir du dossier par des règles fixes
At handover|Au transfert
At closing|À la clôture
Written on request|Rédigé sur demande
Made again|Refait
version {n}|version {n}
Version {n}|Version {n}
A working note for staff. It is not verified clinical information. Check it against the conversation.|Note de travail pour le personnel. Ce n’est pas une information clinique vérifiée. Vérifiez-la avec la conversation.
Reason for contact|Motif du contact
Main enquiries|Demandes principales
Information provided|Informations données
Pending requests|Demandes en attente
Actions completed|Actions réalisées
Recommended follow-up|Suivi recommandé
Escalation reason|Motif de transmission
one per line|une par ligne
Save as a new version|Enregistrer comme nouvelle version
Make it again|Refaire
Make a summary|Faire un résumé
Summary made again|Résumé refait
Summary saved|Résumé enregistré
Earlier versions ({n})|Versions précédentes ({n})
Hide earlier versions|Masquer les versions précédentes
Media received|Média reçu
No consent recorded|Aucun consentement enregistré
Prefer French|Préfèrent le français
Prefer English|Préfèrent l’anglais
Have an email address|Ont une adresse e-mail
Only patients who agreed to news by email, and who have not unsubscribed or bounced, receive it. Opens and clicks are not tracked. With no mail provider connected, nothing is delivered to anyone.|Seuls les patients qui ont accepté de recevoir des nouvelles par e-mail, et qui ne se sont pas désabonnés ni n’ont rebondi, la reçoivent. Les ouvertures et les clics ne sont pas suivis. Sans fournisseur de messagerie connecté, rien n’est livré à personne.
This newsletter was designed in the studio. Open the studio to change its content.|Cette lettre d’information a été conçue dans le studio. Ouvrez le studio pour modifier son contenu.
Trigger|Déclencheur
Current password|Mot de passe actuel
Change it whenever you wish. Other devices are signed out.|Changez-le quand vous le souhaitez. Les autres appareils sont déconnectés.
Media view|Consultation d’un média
Media send|Envoi d’un média
Media transcript edit|Modification d’une transcription
Auth password changed|Mot de passe modifié
User password reset|Mot de passe réinitialisé
Retention policy create|Création d’une règle de conservation
Shift create|Création d’un service
Workflow test|Test d’un workflow
Newsletter test send|Envoi d’essai d’une lettre d’information
Newsletter design|Conception d’une lettre d’information
Task complete|Tâche terminée
Task create|Tâche créée
Contact update|Patient modifié
Contact create|Patient créé
No saved reply matches. Press Escape to write freely.|Aucune réponse enregistrée ne correspond. Appuyez sur Échap pour écrire librement.
Enter picks the first one.|Entrée choisit la première.
Clear the dates|Effacer les dates
Data governance|Gouvernance des données
Policies|Politiques
Clean-ups|Nettoyages
Patient requests|Demandes des patients
Holds|Blocages
Approved policies|Politiques approuvées
Requests open|Demandes ouvertes
Active holds|Blocages actifs
Draft policies|Politiques en brouillon
{n} overdue|{n} en retard
Retention policies|Politiques de conservation
Each needs the rule it comes from, and approval by a second person|Chacune exige la règle dont elle découle et l'approbation d'une seconde personne
New retention policy|Nouvelle politique de conservation
Save as a draft|Enregistrer comme brouillon
Policy saved as a draft|Politique enregistrée comme brouillon
No policies yet|Aucune politique
Nothing is removed until a policy is written, approved and run.|Rien n'est supprimé tant qu'une politique n'est pas rédigée, approuvée et exécutée.
No retention period is set by this system. The hospital decides each period and the rule it comes from. Nothing is removed automatically.|Ce système ne fixe aucune durée de conservation. L'hôpital décide de chaque durée et de la règle dont elle découle. Rien n'est supprimé automatiquement.
What it covers|Ce qu'elle couvre
Keep for (days)|Conserver pendant (jours)
Keep for|Conserver
At least 30. The hospital decides this period.|Au moins 30. L'hôpital décide de cette durée.
The rule it comes from|La règle dont elle découle
The hospital policy or legal obligation. It is kept with the approval.|La politique de l'hôpital ou l'obligation légale. Elle est conservée avec l'approbation.
days|jours
Then|Ensuite
Anonymise|Anonymiser
See what it would affect|Voir ce qu'elle toucherait
Prepare a clean-up|Préparer un nettoyage
Clean-up prepared. Another person must approve it.|Nettoyage préparé. Une autre personne doit l'approuver.
Retire this policy?|Retirer cette politique ?
It can no longer be run.|Elle ne pourra plus être exécutée.
records are old enough right now.|enregistrements sont assez anciens en ce moment.
Only the first batch is counted.|Seul le premier lot est compté.
Records under a hold, and people with an open complaint, follow-up or appointment, are left out.|Les enregistrements sous blocage et les personnes ayant une plainte, un suivi ou un rendez-vous ouvert sont exclus.
Audit logs are never removed here.|Les journaux d'audit ne sont jamais supprimés ici.
Medical records are not held by this system and are never touched by it.|Les dossiers médicaux ne sont pas conservés par ce système et ne sont jamais touchés par lui.
Conversation text|Texte des conversations
Attachments and voice notes|Pièces jointes et notes vocales
Call records|Journal des appels
Inactive patient contacts|Contacts patients inactifs
Newsletter test mailbox|Boîte de test des newsletters
The words of closed conversations and their voice-note transcripts are removed. The dates, channel, outcome and counts stay for reports.|Le texte des conversations closes et les transcriptions des notes vocales sont supprimés. Les dates, canal, issue et totaux restent pour les rapports.
Pictures, documents and voice recordings of closed conversations are deleted. The message stays, marked as removed.|Les images, documents et enregistrements vocaux des conversations closes sont supprimés. Le message reste, marqué comme supprimé.
The caller's number is masked. The date, length and outcome stay for reports.|Le numéro de l'appelant est masqué. La date, la durée et l'issue restent pour les rapports.
Name, number, email, notes and tags are removed from contacts with no activity. Their counts stay in reports.|Le nom, le numéro, l'e-mail, les notes et les étiquettes sont supprimés des contacts sans activité. Leurs totaux restent dans les rapports.
Test emails kept inside the application are deleted. Nobody ever received them.|Les e-mails de test conservés dans l'application sont supprimés. Personne ne les a jamais reçus.
Prepared by one person, approved by another, then carried out once|Préparé par une personne, approuvé par une autre, puis exécuté une seule fois
No clean-ups yet|Aucun nettoyage
Prepare one from an approved policy.|Préparez-en un à partir d'une politique approuvée.
Records|Enregistrements
Approved by|Approuvé par
Carry out|Exécuter
Carry out this clean-up?|Exécuter ce nettoyage ?
The words or files are removed for good. It cannot be undone.|Les textes ou fichiers sont supprimés définitivement. Impossible de revenir en arrière.
Carry it out|L'exécuter
Retention holds|Blocages de conservation
While a hold is active nothing about that person is removed|Tant qu'un blocage est actif, rien concernant cette personne n'est supprimé
Place a hold|Placer un blocage
Place the hold|Placer le blocage
Hold placed|Blocage placé
Hold released|Blocage levé
No holds|Aucun blocage
Place one when records must be kept, for example during a dispute.|Placez-en un quand des dossiers doivent être conservés, par exemple pendant un litige.
Placed by|Placé par
Released|Levé
Release|Lever
Why|Pourquoi
At least 5 characters.|Au moins 5 caractères.
Choose a patient|Choisissez un patient
Patients' requests about their data|Demandes des patients sur leurs données
See, correct or remove. Medical records are held elsewhere|Consulter, corriger ou supprimer. Les dossiers médicaux sont conservés ailleurs
Record a request|Enregistrer une demande
Request recorded|Demande enregistrée
No requests|Aucune demande
Record a request when a patient asks.|Enregistrez une demande quand un patient la fait.
How was the person's identity checked?|Comment l'identité de la personne a-t-elle été vérifiée ?
Why is it refused?|Pourquoi est-elle refusée ?
Prepare the copy|Préparer la copie
Apply the correction|Appliquer la correction
Remove this person's details?|Supprimer les données de cette personne ?
Their name, number, email and the words they wrote are removed for good. Dates and counts stay.|Son nom, son numéro, son e-mail et ses textes sont supprimés définitivement. Les dates et totaux restent.
A copy of their data|Une copie de ses données
Correct a detail|Corriger une information
Remove their details|Supprimer ses données
Detail|Information
New value|Nouvelle valeur
What they asked|Ce qu'ils ont demandé
copy of their data|copie de ses données
This copy is shown once and is not kept. Give it to the patient only after the identity check, in person or by a secure way.|Cette copie est affichée une seule fois et n'est pas conservée. Remettez-la au patient seulement après la vérification d'identité, en personne ou de façon sécurisée.
Download|Télécharger
Blocked: see the reasons|Bloqué : voir les raisons
On leave|En congé
On a break|En pause
On shift|En service
Not scheduled|Non planifié
Not online|Pas en ligne
No shift|Sans service
On shift now|En service maintenant
Scheduled but not online|Planifiés mais pas en ligne
Online without a shift|En ligne sans service
Check on them|À vérifier
Today is a closed holiday: {name}. Only urgent cases are handed out.|Aujourd'hui est un jour férié fermé : {name}. Seuls les cas urgents sont distribués.
Staff now|Personnel en ce moment
No staff to show|Aucun personnel à afficher
Staff who answer patients appear here.|Le personnel qui répond aux patients apparaît ici.
Rota|Planning
Open follow-ups|Suivis ouverts
Hours this week|Heures cette semaine
Edit shift|Modifier le service
Plan a shift|Planifier un service
Save shift|Enregistrer le service
Shift saved|Service enregistré
Shift removed|Service supprimé
Earlier than 'From' means the next morning.|Plus tôt que « De » signifie le lendemain matin.
Break from|Pause de
Break to|Pause à
The department they answer for. Empty means any.|Le service pour lequel ils répondent. Vide : tous.
I accept the warnings, if any|J'accepte les avertissements éventuels
Remove the shift|Supprimer le service
Remove this shift?|Supprimer ce service ?
The person is told.|La personne est prévenue.
Week|Semaine
Repeat for 4 weeks|Répéter pendant 4 semaines
Copy this week to the next 4 weeks?|Copier cette semaine sur les 4 suivantes ?
Shifts that clash with leave or other shifts are skipped.|Les services qui chevauchent un congé ou un autre service sont ignorés.
Copy|Copier
shifts copied|services copiés
skipped because of a clash|ignorés à cause d'un chevauchement
Shifts this week|Services de la semaine
Routing and the schedule|Distribution et planning
When this is on, a waiting conversation goes only to someone who is on a shift right now, not on a break and not on leave. Urgent cases still go to anyone who is free. It is off until a rota has been entered.|Quand ceci est activé, une conversation en attente va seulement à une personne en service, ni en pause ni en congé. Les cas urgents vont toujours à toute personne libre. Désactivé tant qu'un planning n'est pas saisi.
Follow the schedule when handing out conversations|Suivre le planning pour distribuer les conversations
People needed while the hospital is open|Personnes nécessaires pendant l'ouverture
Cover for the next 7 days|Couverture des 7 prochains jours
{n} hours are below the number needed|{n} heures sont sous le nombre requis
Every open hour has enough people|Chaque heure d'ouverture a assez de personnes
People on duty each hour|Personnes de service chaque heure
below the number needed|sous le nombre requis
Shaded: open hours with fewer people than needed. Faded: the hospital is closed.|Ombré : heures d'ouverture avec moins de personnes que nécessaire. Estompé : l'hôpital est fermé.
Ask for leave|Demander un congé
No leave recorded|Aucun congé enregistré
Requests appear here.|Les demandes apparaissent ici.
Annual leave|Congé annuel
Sick leave|Congé maladie
Training|Formation
Days|Jours
Refuse|Refuser
Request sent|Demande envoyée
Decided. Shifts to rearrange:|Décidé. Services à réorganiser :
Hospital holidays|Jours fériés de l'hôpital
On a closed holiday only urgent cases are handed out|Un jour férié fermé, seuls les cas urgents sont distribués
Add a holiday|Ajouter un jour férié
No holidays listed|Aucun jour férié
Add the days the hospital is closed.|Ajoutez les jours de fermeture de l'hôpital.
Holiday added|Jour férié ajouté
Open as usual|Ouvert comme d'habitude
Cover|Couverture
Holidays|Jours fériés
Each person still sets their own status in the top bar. The schedule says who is meant to be working; the status says who is.|Chaque personne règle toujours son statut dans la barre du haut. Le planning dit qui doit travailler ; le statut dit qui travaille.
You are on leave today.|Vous êtes en congé aujourd'hui.
You are on a break.|Vous êtes en pause.
You are on shift until {time}.|Vous êtes en service jusqu'à {time}.
You have no shift right now.|Vous n'avez pas de service en ce moment.
My shifts|Mes services
My leave|Mes congés
No shifts planned|Aucun service planifié
Your supervisor plans shifts. You are told when one is added.|Votre superviseur planifie les services. Vous êtes prévenu à chaque ajout.
No leave planned|Aucun congé prévu
Ask for leave and a supervisor decides.|Demandez un congé et un superviseur décide.
Coming holidays|Prochains jours fériés
closed|fermé
Break|Pause
My schedule|Mon planning
Condition (yes or no)|Condition (oui ou non)
Decision (several ways)|Décision (plusieurs voies)
Action|Action
Tell staff|Prévenir le personnel
Wait|Attendre
Ask for approval|Demander une approbation
Hand over to a person|Passer à une personne
Supervisors|Superviseurs
The person handling the conversation|La personne qui gère la conversation
Everyone who answers patients|Tous ceux qui répondent aux patients
Appointment staff|Personnel des rendez-vous
Administrators|Administrateurs
Anyone who manages follow-ups|Tous ceux qui gèrent les suivis
Try again if it fails|Réessayer en cas d'échec
Once|Une fois
Twice|Deux fois
Three times|Trois fois
If it still fails|Si cela échoue encore
Stop and show the problem|Arrêter et montrer le problème
Carry on with the next step|Passer à l'étape suivante
How|Comment
Value|Valeur
For 'is one of', separate with commas.|Pour « est l'un de », séparez par des virgules.
Look at|Regarder
Wait (minutes)|Attendre (minutes)
Who can approve|Qui peut approuver
What they are asked|Ce qu'on leur demande
Who is told|Qui est prévenu
Do this|Faire ceci
Follow-up title|Titre du suivi
Due in (minutes)|Échéance dans (minutes)
Given to|Confié à
Step name|Nom de l'étape
Delete step|Supprimer l'étape
Add a step|Ajouter une étape
Add step|Ajouter l'étape
Then go to|Puis aller à
If yes, go to|Si oui, aller à
If no, go to|Si non, aller à
Any other value, go to|Pour toute autre valeur, aller à
Add a value to look for|Ajouter une valeur à chercher
End here|Terminer ici
Which event|Quel événement
After how many minutes|Après combien de minutes
How many hours before|Combien d'heures avant
Run every (minutes)|Exécuter toutes les (minutes)
Design|Conception
Start|Début
Test this workflow|Tester ce workflow
Run the test|Lancer le test
Waiting for your approval|En attente de votre approbation
Reject|Refuser
Cancel run|Annuler l'exécution
Edit the design|Modifier la conception
Publish again|Publier à nouveau
Publish the changes|Publier les modifications
Start now|Lancer maintenant
Start it now?|Le lancer maintenant ?
The steps are carried out for real.|Les étapes sont réellement exécutées.
Published versions|Versions publiées
Copy into the draft|Copier dans le brouillon
Copied into the draft. Publish it to use it.|Copié dans le brouillon. Publiez-le pour l'utiliser.
Live: version {n}|En service : version {n}
Not published|Non publié
changes not published|modifications non publiées
steps|étapes
Start from|Partir de
A blank workflow|Un workflow vide
No steps yet. Open the design to add them.|Aucune étape. Ouvrez la conception pour en ajouter.
Nothing was recorded.|Rien n'a été enregistré.
A test changes nothing. Nobody is told, nothing is created and no message is sent. Each step says what it would do.|Un test ne change rien. Personne n'est prévenu, rien n'est créé et aucun message n'est envoyé. Chaque étape dit ce qu'elle ferait.
Steps are carried out for real once a workflow is published: staff are told and follow-ups are created. Messages to patients are only delivered through connected channels. Use Test first.|Les étapes sont réellement exécutées une fois un workflow publié : le personnel est prévenu et des suivis sont créés. Les messages aux patients ne partent que par des canaux connectés. Utilisez d'abord Test.
The message is only delivered when the patient's channel is connected. Until then it is recorded as simulated.|Le message n'est remis que si le canal du patient est connecté. D'ici là, il est enregistré comme simulé.
AI hands over to a person|L'IA passe à une personne
After-hours message|Message hors des heures d'ouverture
Missed call|Appel manqué
Unanswered message|Message sans réponse
Complaint escalation|Escalade d'une plainte
Target missed|Objectif manqué
Answer to a campaign|Réponse à une campagne
The AI asks for a person|L'IA demande une personne
A patient writes when the hospital is closed|Un patient écrit alors que l'hôpital est fermé
A patient's message has no answer after some minutes|Le message d'un patient reste sans réponse après quelques minutes
A call ended without anyone speaking|Un appel s'est terminé sans que personne ne parle
A complaint is opened|Une plainte est ouverte
A patient did not come to an appointment|Un patient n'est pas venu à son rendez-vous
An appointment is coming up|Un rendez-vous approche
A reply or resolution target is missed|Un objectif de réponse ou de résolution est manqué
A follow-up is overdue|Un suivi est en retard
A patient answers a campaign or broadcast|Un patient répond à une campagne ou à une diffusion
Newsletter studio|Studio de newsletter
Add a block|Ajouter un bloc
Blocks|Blocs
Block settings|Réglages du bloc
Header|En-tête
Text|Texte
Image|Image
Button|Bouton
Two columns|Deux colonnes
Divider|Séparateur
Space|Espace
Footer|Pied de page
Move up|Monter
Move down|Descendre
Delete block|Supprimer le bloc
Select a block to change it.|Sélectionnez un bloc pour le modifier.
Choose a template above, or add your first block.|Choisissez un modèle ci-dessus ou ajoutez un premier bloc.
Look and feel|Apparence
Hospital name|Nom de l'hôpital
Address in the footer|Adresse dans le pied de page
Brand colour|Couleur de la marque
Save as a template|Enregistrer comme modèle
Name for the template|Nom du modèle
Start from a template|Partir d'un modèle
Choose…|Choisir…
Save design|Enregistrer la conception
Design saved|Conception enregistrée
Unsaved changes|Modifications non enregistrées
Preview line|Ligne d'aperçu
Computer|Ordinateur
Newsletter preview|Aperçu de la newsletter
Things to fix|À corriger
Fix|À corriger
Check|À vérifier
No problems found.|Aucun problème trouvé.
Send a test|Envoyer un test
Send test|Envoyer un test
Staff email address|Adresse e-mail du personnel
Save the design first|Enregistrez d'abord la conception
Test mailbox|Boîte de test
These were kept here. Nobody received them.|Ces messages sont conservés ici. Personne ne les a reçus.
Replace the current design with this template?|Remplacer la conception actuelle par ce modèle ?
Close without saving your changes?|Fermer sans enregistrer vos modifications ?
Open the studio|Ouvrir le studio
Design in the studio|Concevoir dans le studio
People who will not receive emails|Personnes qui ne recevront pas d'e-mails
Unsubscribed|Désabonné
Address bounced|Adresse rejetée
Added by staff|Ajouté par le personnel
Search addresses|Rechercher des adresses
Add an address|Ajouter une adresse
Added to the list|Ajouté à la liste
Removed from the list|Retiré de la liste
Why is this address being removed?|Pourquoi cette adresse est-elle retirée ?
Picture address|Adresse de l'image
Must start with https://|Doit commencer par https://
Describe the picture|Décrivez l'image
Line under the title|Ligne sous le titre
Button text|Texte du bouton
Link|Lien
Height (pixels)|Hauteur (pixels)
Left column|Colonne de gauche
Right column|Colonne de droite
Why they receive this|Pourquoi ils reçoivent ceci
Follow-ups|Suivis
Follow-up|Suivi
Callback|Rappel
Missed appointment|Rendez-vous manqué
Optical order to collect|Commande optique à remettre
Add a follow-up|Ajouter un suivi
Follow-up added|Suivi ajouté
What needs to be done|Ce qu'il faut faire
Type|Type
Reminder|Rappel
No reminder|Aucun rappel
15 minutes before|15 minutes avant
1 hour before|1 heure avant
4 hours before|4 heures avant
1 day before|1 jour avant
Repeat|Répéter
Does not repeat|Ne se répète pas
Every day|Chaque jour
Every week|Chaque semaine
Every month|Chaque mois
Repeat until|Répéter jusqu'au
Optional. Needs a due date.|Facultatif. Nécessite une échéance.
Give to|Confier à
Leave empty to keep it yourself.|Laissez vide pour le garder.
Notes|Notes
Complete this follow-up|Terminer ce suivi
Mark as done|Marquer comme fait
What happened|Ce qui s'est passé
Optional. For example: patient told, glasses collected.|Facultatif. Par exemple : patient informé, lunettes retirées.
Done. The next one is scheduled.|Fait. Le suivant est planifié.
Follow-up completed|Suivi terminé
Give this follow-up to someone|Confier ce suivi à quelqu'un
Reassign|Réassigner
Follow-up reassigned|Suivi réassigné
Nobody (anyone can take it)|Personne (chacun peut le prendre)
Take it|Le prendre
Take this follow-up?|Prendre ce suivi ?
It is yours now|Il est à vous
Passed to a supervisor|Transmis à un superviseur
No due date|Sans échéance
Outcome|Résultat
Due today|Échéance aujourd'hui
This week|Cette semaine
Everyone|Tout le monde
Whose|De qui
Show as|Afficher en
Calendar|Calendrier
Next four weeks|Quatre prochaines semaines
Nothing to do here|Rien à faire ici
No follow-up is late.|Aucun suivi n'est en retard.
Follow-ups you add or are given appear here.|Les suivis que vous ajoutez ou recevez apparaissent ici.
Nothing planned|Rien de prévu
The next four weeks have no follow-ups with a due date.|Aucun suivi avec échéance dans les quatre prochaines semaines.
Calls to return, patients to chase, orders to collect.|Appels à rendre, patients à relancer, commandes à remettre.
Workload|Charge de travail
Open follow-ups by person.|Suivis ouverts par personne.
No follow-ups for this patient.|Aucun suivi pour ce patient.
Consent history|Historique du consentement
Add a patient|Ajouter un patient
Edit patient|Modifier le patient
Patient added|Patient ajouté
Patient record saved|Fiche patient enregistrée
Administrative details only. Do not write medical information here.|Informations administratives uniquement. N'écrivez pas d'informations médicales ici.
With the country code, for example +237…|Avec l'indicatif du pays, par exemple +237…
Prefers to be contacted by|Préfère être contacté par
No preference|Aucune préférence
Telephone call|Appel téléphonique
Not recorded|Non enregistré
Agreed to messages|A accepté les messages
Asked not to be messaged|A demandé à ne pas recevoir de messages
Patient number|Numéro de patient
The hospital's own reference, if known.|La référence de l'hôpital, si elle est connue.
Separated by commas. Example: insurance, glaucoma clinic|Séparées par des virgules. Exemple : assurance, clinique du glaucome
Messages (phone)|Messages (téléphone)
Messages (email)|Messages (courriel)
Where did the patient say so?|Où le patient l'a-t-il indiqué ?
Kept with the change. Example: at the front desk, on the phone.|Conservé avec la modification. Exemple : à l'accueil, par téléphone.
Possible duplicates|Doublons possibles
Review and merge|Examiner et fusionner
Merge these two records?|Fusionner ces deux fiches ?
Merge|Fusionner
Keep which record?|Quelle fiche conserver ?
These are the same person.|Il s'agit de la même personne.
Your password|Votre mot de passe
Enter your own password to confirm.|Saisissez votre propre mot de passe pour confirmer.
The two records are now one|Les deux fiches n'en forment plus qu'une
No duplicates found|Aucun doublon trouvé
Group|Groupe
All patients|Tous les patients
Prefers|Préfère
Phone messages|Messages téléphone
Email messages|Messages courriel
Choose your own password|Choisissez votre mot de passe
Reset password|Réinitialiser le mot de passe
Change password|Changer le mot de passe
Password changed|Mot de passe modifié
Managed by a Super Administrator|Géré par un super administrateur
New password|Nouveau mot de passe
New password again|Nouveau mot de passe (confirmation)
Roles an IT Administrator may manage|Rôles qu'un administrateur informatique peut gérer
Record a voice note|Enregistrer une note vocale
Send voice note|Envoyer la note vocale
Add voice note|Ajouter la note vocale
Discard the recording|Supprimer l'enregistrement
Play voice note|Écouter la note vocale
Pause voice note|Mettre en pause
Stop|Arrêter
Recording|Enregistrement
Your recording|Votre enregistrement
Voice note position|Position de la note vocale
Automatic transcript|Transcription automatique
Typed by staff|Saisi par le personnel
Correct the transcript|Corriger la transcription
Type the transcript|Saisir la transcription
Transcript|Transcription
Transcript saved|Transcription enregistrée
Transcribing…|Transcription en cours…
No speech-to-text service is connected. Listen to the voice note, or type what it says.|Aucun service de transcription n'est connecté. Écoutez la note vocale ou saisissez son contenu.
The voice note could not be transcribed. Listen to it, or type what it says.|La note vocale n'a pas pu être transcrite. Écoutez-la ou saisissez son contenu.
The image could not be opened.|L'image n'a pas pu être ouverte.
The voice note could not be opened.|La note vocale n'a pas pu être ouverte.
Image sent in the conversation: {x}|Image envoyée dans la conversation : {x}
Download {x}|Télécharger {x}
Added to the conversation|Ajouté à la conversation
This browser cannot record sound.|Ce navigateur ne peut pas enregistrer le son.
The microphone is blocked. Allow it in the browser to record.|Le microphone est bloqué. Autorisez-le dans le navigateur pour enregistrer.
Me|Moi
Urgent|Urgent
Anyone|Tout le monde
Handled by|Traité par
AI or staff|IA ou personnel
Any priority|Toute priorité
Waiting for a person|En attente d'une personne
Search message text|Chercher dans les messages
Wall display|Écran mural
Contact centre now|Le centre de contact en ce moment
Full screen|Plein écran
Back to the application|Retour à l’application
The figures could not be refreshed. The last figures are shown.|Les chiffres n’ont pas pu être actualisés. Les derniers chiffres sont affichés.
Right now|En ce moment
Patients waiting|Patients en attente
Longest wait|Attente la plus longue
Staff available|Personnel disponible
Closed now|Fermé actuellement
Waiting by channel|Attente par canal
Nobody is waiting.|Personne n’attend.
Replies within target, today|Réponses dans l’objectif, aujourd’hui
No target was measured today.|Aucun objectif mesuré aujourd’hui.
Messages received today, by hour|Messages reçus aujourd’hui, par heure
Messages received today by hour|Messages reçus aujourd’hui par heure
Alerts|Alertes
Attention|Attention
For information|Pour information
{n} urgent or high-priority escalations are waiting|{n} escalades urgentes ou prioritaires attendent
{n} patients have waited over 15 minutes|{n} patients attendent depuis plus de 15 minutes
{n} conversations are past their reply target|{n} conversations ont dépassé leur objectif de réponse
The AI assistant is switched off; staff only|L’assistant IA est désactivé ; personnel uniquement
The contact centre is closed; no staff are expected|Le centre de contact est fermé ; aucun personnel n’est attendu
Nothing needs attention.|Rien ne demande d’attention.
Counts only. No patient names or messages are shown on this screen.|Chiffres uniquement. Aucun nom de patient ni message n’apparaît sur cet écran.
MICEI Signature|MICEI Signature
The default. Teal navigation and actions.|Thème par défaut. Navigation et actions sarcelle.
Executive Blue|Bleu direction
Ocean|Océan
Deep sea blue with cyan.|Bleu profond et cyan.
Emerald|Émeraude
Calm, natural green.|Un vert calme et naturel.
Platinum|Platine
Cool slate, very restrained.|Ardoise froide, très sobre.
Midnight|Minuit
Graphite|Graphite
Champagne|Champagne
Warm charcoal with gold.|Anthracite chaud et or.
Amethyst|Améthyste
Purple navigation and actions.|Navigation et actions violettes.
Hospital default|Réglage de l’hôpital
Used by everyone who has not chosen a theme of their own.|Utilisé par toute personne qui n’a pas choisi son propre thème.
Default theme|Thème par défaut
No hospital default|Aucun réglage de l’hôpital
The default was not saved. Try again.|Le réglage n’a pas été enregistré. Réessayez.
Added an email template|Modèle d’e-mail ajouté
Changed an email template|Modèle d’e-mail modifié
Retried a campaign|Campagne relancée
Retried a newsletter|Lettre d’information relancée
Retried a broadcast|Diffusion relancée
Asked for a draft|Brouillon demandé
Rated an AI reply|Réponse de l’IA évaluée
Recorded attendance|Présence enregistrée
Changed message consent|Consentement modifié
Patient unsubscribed|Désabonnement d’un patient
Changed who handles a conversation|Prise en charge modifiée
Downloaded an email file|Pièce jointe téléchargée
Cancelled a scheduled email|E-mail programmé annulé
Sent an email again|E-mail renvoyé
Wrote an email|E-mail rédigé
Changed an email conversation|Conversation e-mail modifiée
Deleted an email template|Modèle d’e-mail supprimé
Saved a mailbox|Boîte aux lettres enregistrée
Cancelled a newsletter|Lettre d’information annulée
Changed a waiting-list entry|Liste d’attente modifiée
Rating saved|Évaluation enregistrée
Rate this AI reply|Évaluer cette réponse de l’IA
Helpful|Utile
Wrong|Fausse
Unsafe|Dangereuse
Summarise|Résumer
Written by an AI model. Check it.|Rédigé par un modèle d’IA. À vérifier.
Put together from the record by fixed rules, not by AI.|Composé à partir du dossier par des règles fixes, sans IA.
Draft a reply|Préparer une réponse
Draft placed in the reply box. Check it before sending.|Brouillon placé dans la zone de réponse. Vérifiez avant d’envoyer.
Limits saved|Limites enregistrées
Usage limits|Limites d’utilisation
0 means no limit. When a limit is reached, patients receive approved document text instead of a model answer.|0 signifie sans limite. Une limite atteinte, les patients reçoivent le texte des documents approuvés au lieu d’une réponse du modèle.
A limit is reached now. No model is being called.|Une limite est atteinte. Aucun modèle n’est appelé.
Model requests per day|Requêtes au modèle par jour
Tokens per day|Jetons par jour
AI replies per conversation|Réponses de l’IA par conversation
After this many, the patient goes to staff.|Au-delà, le patient est confié au personnel.
Stop at the monthly budget|Arrêter au budget mensuel
The budget is set on the Costs page. Amounts are estimates.|Le budget se règle sur la page Coûts. Les montants sont des estimations.
No, only warn|Non, seulement avertir
Staff drafts with an outside model|Brouillons avec un modèle externe
Sends conversation text, with names, phone numbers and emails masked, to the provider. Needs hospital authorisation.|Envoie le texte de la conversation au fournisseur, noms, téléphones et e-mails masqués. Nécessite l’autorisation de l’hôpital.
Not authorised|Non autorisés
Authorised|Autorisés
Staff ratings of AI replies|Évaluation des réponses de l’IA par le personnel
Last 30 days.|30 derniers jours.
Rated|Évaluées
No reply has been marked wrong or unsafe.|Aucune réponse signalée comme fausse ou dangereuse.
The AI usage limit was reached|La limite d’utilisation de l’IA est atteinte
Patients now receive approved document text instead of model answers.|Les patients reçoivent le texte des documents approuvés au lieu des réponses du modèle.
An AI reply was marked unsafe|Une réponse de l’IA a été jugée dangereuse
Routing saved|Routage enregistré
Limits which conversations and mailboxes this person receives.|Limite les conversations et les boîtes que cette personne reçoit.
Languages spoken|Langues parlées
Handles best|Traite le mieux
Languages and skills are preferences. A patient is not left waiting when nobody matches.|Les langues et compétences sont des préférences. Un patient n’attend pas faute de correspondance.
Move to a colleague after (minutes)|Passer à un collègue après (minutes)
When the assigned agent has not taken it up, or has left. 0 keeps the first choice.|Quand l’agent désigné ne l’a pas prise en charge ou est parti. 0 conserve le premier choix.
Outside these hours only urgent cases are handed out, and patients waiting for staff are told.|En dehors de ces heures, seuls les cas urgents sont attribués et les patients en attente sont prévenus.
Not used|Non utilisées
Use these hours|Utiliser ces heures
Open days|Jours d’ouverture
Opens at|Ouvre à
Closes at|Ferme à
MICEI must confirm the hours and these messages before real use.|Le MICEI doit valider les heures et ces messages avant tout usage réel.
Message when closed, in English|Message hors ouverture, en anglais
Message when closed, in French|Message hors ouverture, en français
A waiting conversation was moved to another agent|Une conversation en attente a été confiée à un autre agent
Sending is simulated unless real delivery has been set up on the server. No mail server is connected for incoming email unless IT configured one.|L’envoi est simulé tant que l’envoi réel n’est pas configuré. Aucun serveur ne reçoit les e-mails tant que le service informatique ne l’a pas configuré.
Mail|Messagerie
Mailboxes|Boîtes aux lettres
Figures|Chiffres
Assigned to me|Attribués à moi
Drafts|Brouillons
Not delivered|Non distribués
Folder|Dossier
Mailbox|Boîte aux lettres
All mailboxes|Toutes les boîtes
Search email|Chercher dans les e-mails
Simulate an incoming email|Simuler un e-mail entrant
Nothing here|Rien ici
Emails in this folder appear here.|Les e-mails de ce dossier apparaissent ici.
No email selected|Aucun e-mail sélectionné
Choose a conversation, or write a new email.|Choisissez une conversation ou rédigez un e-mail.
Incoming email simulated|E-mail entrant simulé
Receive|Recevoir
From|De
Mailbox saved|Boîte enregistrée
Everyone who answers email|Tous ceux qui répondent aux e-mails
Shared addresses. IT connects the mail server separately.|Adresses partagées. Le service informatique connecte le serveur séparément.
New mailbox|Nouvelle boîte
No shared mailbox yet|Aucune boîte partagée
Add the hospital's reception or department addresses.|Ajoutez les adresses de l’accueil ou des services.
Edit mailbox|Modifier la boîte
Received, 30 days|Reçus, 30 jours
Outgoing, 30 days|Envoyés, 30 jours
{n} simulated|{n} simulés
Waiting for a reply|En attente de réponse
Typical reply time|Délai de réponse habituel
Half of replies are quicker|La moitié des réponses sont plus rapides
Opens and clicks are not tracked.|Les ouvertures et les clics ne sont pas suivis.
The email could not be sent yet. It will be tried again.|L’e-mail n’a pas encore pu être envoyé. Un nouvel essai aura lieu.
Email scheduled|E-mail programmé
Delete this draft?|Supprimer ce brouillon ?
The draft and its files are removed.|Le brouillon et ses fichiers sont supprimés.
Reply|Répondre
Saving|Enregistrement
The draft is not saved|Le brouillon n’est pas enregistré
To|À
From mailbox|Depuis la boîte
My own messages|Mes messages
Copy to|Copie à
Staff or patients in the directory, separated by commas.|Personnel ou patients de l’annuaire, séparés par des virgules.
Hidden copy|Copie cachée
**bold**, _italic_, and lines starting with a dash make a list. Your signature is added when you send.|**gras**, _italique_, et les lignes commençant par un tiret font une liste. Votre signature est ajoutée à l’envoi.
Attach a file|Joindre un fichier
PDF, PNG, JPG, DOCX or TXT, up to 5 MB. Files are not scanned for viruses.|PDF, PNG, JPG, DOCX ou TXT, 5 Mo au plus. Les fichiers ne sont pas analysés contre les virus.
Send later|Envoyer plus tard
Leave empty to send now. In the time zone of this computer.|Laissez vide pour envoyer maintenant. Heure de cet ordinateur.
Delete draft|Supprimer le brouillon
Email updated|E-mail mis à jour
Separated by commas.|Séparées par des virgules.
Close conversation|Clore la conversation
Reopen|Rouvrir
Continue writing|Continuer à rédiger
Send now|Envoyer maintenant
Cancel sending|Annuler l’envoi
An email was assigned to you|Un e-mail vous a été attribué
Write|Rédiger
My signature|Ma signature
Emails are recorded as simulated unless real delivery has been set up on the server. Replies from patients do not arrive here yet.|Les e-mails sont enregistrés comme simulés tant que l’envoi réel n’est pas configuré sur le serveur. Les réponses des patients n’arrivent pas encore ici.
The email could not be sent|L’e-mail n’a pas pu être envoyé
Recorded as simulated. Nothing left this computer.|Enregistré comme simulé. Rien n’a quitté cet ordinateur.
Email sent|E-mail envoyé
Replace what you wrote?|Remplacer votre texte ?
The template takes the place of the subject and message.|Le modèle remplace l’objet et le message.
Replace|Remplacer
New email|Nouvel e-mail
Find a patient with an email address|Trouver un patient avec une adresse e-mail
No patient with a usable email address matches. Add the address on the patient record.|Aucun patient avec une adresse utilisable ne correspond. Ajoutez l’adresse sur la fiche du patient.
Choose the patient first so that the name and language are filled in.|Choisissez d’abord le patient pour remplir le nom et la langue.
Choose a template|Choisir un modèle
Your signature is added when you send.|Votre signature est ajoutée à l’envoi.
Send email|Envoyer l’e-mail
Your messages. Supervisors and administrators see everyone's.|Vos messages. Les superviseurs et administrateurs voient ceux de tous.
No emails yet|Aucun e-mail
Emails you write appear here.|Les e-mails que vous rédigez apparaissent ici.
Written by|Rédigé par
Write {name} where the patient's name belongs.|Écrivez {name} à l’emplacement du nom du patient.
New template|Nouveau modèle
No templates yet|Aucun modèle
Save wording that staff send often.|Enregistrez les textes souvent envoyés.
Delete this template?|Supprimer ce modèle ?
Emails already sent are not changed.|Les e-mails déjà envoyés ne changent pas.
Edit template|Modifier le modèle
Template saved|Modèle enregistré
Template deleted|Modèle supprimé
Added under every email you write.|Ajoutée sous chaque e-mail que vous rédigez.
Signature|Signature
Signature saved|Signature enregistrée
Sending stays simulated until OUTBOUND_BULK_ENABLED is true.|L’envoi reste simulé tant que OUTBOUND_BULK_ENABLED n’est pas activé.
Colours from your description|Couleurs tirées de votre description
Set EMAIL_WEBHOOK_SECRET and add the webhook in Brevo to track bounces and deliveries.|Définissez EMAIL_WEBHOOK_SECRET et ajoutez le webhook dans Brevo pour suivre les rejets et les remises.
A real records connector|Un véritable connecteur de dossiers
Only a development stand-in exists. The supplier's technical documents are needed.|Seul un substitut de développement existe. La documentation technique du fournisseur est nécessaire.
Last 30 days: {a} attended, {b} did not ({p}). Times are in Cameroon local time.|30 derniers jours : {a} venus, {b} absents ({p}). Heures locales du Cameroun.
Added to the waiting list|Ajouté à la liste d’attente
Waiting list updated|Liste d’attente mise à jour
Waiting list|Liste d’attente
Longest wait first. Patients are not messaged automatically: call them, then book under Available times.|Les plus anciens d’abord. Aucun message automatique aux patients : appelez-les, puis réservez dans Créneaux disponibles.
Add patient|Ajouter un patient
No one is on the waiting list|La liste d’attente est vide
Add patients who want an earlier appointment.|Ajoutez les patients qui souhaitent un rendez-vous plus tôt.
Note|Note
Waiting since|En attente depuis
Next free place|Prochaine place libre
Remove from the waiting list?|Retirer de la liste d’attente ?
The patient will no longer be listed.|Le patient ne sera plus sur la liste.
Remove|Retirer
Add to the waiting list|Ajouter à la liste d’attente
Add|Ajouter
Attendance recorded|Présence enregistrée
Did not attend|Absent
A place opened for the waiting list|Une place s’est libérée pour la liste d’attente
Routing|Acheminement
Who receives a conversation that needs a person.|Qui reçoit une conversation qui demande une personne.
Assign automatically|Attribuer automatiquement
To the available agent with the fewest open conversations. Urgent cases still alert everyone.|À l’agent disponible qui a le moins de conversations ouvertes. Les urgences alertent toujours tout le monde.
No, staff pick from the queue|Non, le personnel choisit dans la file
Most open conversations per agent|Maximum de conversations ouvertes par agent
Team workload|Charge de l’équipe
Automatic assignment is on.|L’attribution automatique est activée.
Automatic assignment is off: staff pick from the queue.|L’attribution automatique est désactivée : le personnel choisit dans la file.
Availability|Disponibilité
Open conversations|Conversations ouvertes
Contact subscription|Abonnement du patient
Contact unsubscribe|Désabonnement du patient
No number or address|Ni numéro ni adresse
Refused messages|A refusé les messages
Waiting to be sent|En attente d’envoi
Being sent|Envoi en cours
Skipped|Ignoré
Everyone who agreed|Tous ceux qui ont accepté
English speakers|Patients anglophones
French speakers|Patients francophones
Queued to be tried again|Remis en file d’attente
Sending is simulated. Nothing leaves this computer.|L’envoi est simulé. Rien ne quitte cet ordinateur.
Would receive it now|Le recevraient maintenant
Try the failed ones again|Réessayer les échecs
Saved|Enregistré
Messages the patient agreed to|Messages acceptés par le patient
Email address|Adresse e-mail
News by email|Actualités par e-mail
WhatsApp and SMS|WhatsApp et SMS
Change|Modifier
After changing the address, record the patient's agreement again.|Après avoir changé l’adresse, enregistrez de nouveau l’accord du patient.
Sending is simulated unless the server has been set up for real delivery.|L’envoi est simulé tant que le serveur n’est pas configuré pour l’envoi réel.
Only patients who agreed to messages are written to. WhatsApp campaigns reach nobody in live use: use a broadcast with an approved template.|Seuls les patients qui ont accepté les messages sont contactés. En service réel, les campagnes WhatsApp n’atteignent personne : utilisez une diffusion avec un modèle approuvé.
Write the message before submitting it.|Rédigez le message avant de le soumettre.
Message (English)|Message (anglais)
Message (French)|Message (français)
Sent to patients who prefer French.|Envoyé aux patients qui préfèrent le français.
Send to|Envoyer à
Cancel this newsletter?|Annuler cette lettre d’information ?
A cancelled newsletter cannot be started again.|Une lettre annulée ne peut pas être relancée.
Cancel newsletter|Annuler la lettre
Newsletter cancelled|Lettre d’information annulée
Only patients who agreed to news by email receive it. Only the plain text is sent; opens and clicks are not tracked.|Seuls les patients qui ont accepté les actualités par e-mail la reçoivent. Seul le texte brut est envoyé ; les ouvertures et les clics ne sont pas suivis.
Handover|Passation
Nobody|Personne
Conversation updated|Conversation mise à jour
Patient messages|Messages du patient
Staff replies|Réponses du personnel
Why passed to staff|Motif du transfert
Latest from the patient|Derniers messages du patient
Suggested replies|Réponses suggérées
No published document answers the last message.|Aucun document publié ne répond au dernier message.
A conversation was assigned to you|Une conversation vous a été attribuée
Under 5 min|Moins de 5 min
5 to 15 min|5 à 15 min
15 to 60 min|15 à 60 min
1 to 4 hours|1 à 4 heures
Over 4 hours|Plus de 4 heures
Command Centre|Centre de commande
Appearance|Apparence
Choose 7 days or more to see the pattern.|Choisissez 7 jours ou plus pour voir la tendance.
Channels over time|Canaux dans le temps
Stacked: the full column is all four channels.|Empilé : la colonne entière réunit les quatre canaux.
Busy days|Jours chargés
Darker squares had more conversations. Dates in UTC.|Plus la case est foncée, plus il y a eu de conversations. Dates en UTC.
This period: {a}. Period before: {b}.|Cette période : {a}. Période précédente : {b}.
Highest: {d}, {m}.|Maximum : {d}, {m}.
Fewer|Moins
More#amount|Plus
This period|Cette période
Period before|Période précédente
Updating as messages arrive.|Mise à jour à l’arrivée des messages.
Updating every 15 seconds.|Mise à jour toutes les 15 secondes.
Figures cover the 200 most recent open conversations.|Les chiffres portent sur les 200 conversations ouvertes les plus récentes.
{a} with AI, {b} with staff|{a} avec l’IA, {b} avec le personnel
Waiting with no staff member|En attente sans membre du personnel
Open escalations, high or urgent|Escalades ouvertes, élevées ou urgentes
{p} first replies on time, 7 days|{p} de premières réponses à temps, 7 jours
No target was measured|Aucun objectif mesuré
Open the inbox|Ouvrir la boîte de réception
Active conversations|Conversations actives
Unassigned|Non attribuée
Urgent alerts|Alertes urgentes
Late against targets|En retard sur les objectifs
Queue|File d’attente
Longest wait first.|L’attente la plus longue d’abord.
How long people have waited|Durée d’attente
Who is handling open conversations|Qui traite les conversations ouvertes
Open conversations by channel|Conversations ouvertes par canal
Staff availability|Disponibilité du personnel
Active accounts, as each person set it.|Comptes actifs, selon le choix de chacun.
Open tickets by department|Tickets ouverts par service
Channel connections|Connexions des canaux
Configuration, not a live test.|Configuration, sans test en direct.
open#count|ouvertes
No department|Sans service
No urgent alerts|Aucune alerte urgente
High and urgent escalations appear here.|Les escalades élevées et urgentes apparaissent ici.
No open conversations|Aucune conversation ouverte
Open conversations appear here.|Les conversations ouvertes apparaissent ici.
No open tickets|Aucun ticket ouvert
Holder|Responsable
Theme|Thème
Clinical Teal|Sarcelle clinique
The default. Navy navigation with teal actions.|Par défaut. Navigation marine, actions sarcelle.
Enterprise Blue|Bleu entreprise
A familiar corporate blue.|Un bleu professionnel familier.
Midnight Command|Commande de nuit
Deep navy for wall screens and night shifts.|Marine profond pour les écrans muraux et les gardes de nuit.
Royal Indigo|Indigo royal
Indigo navigation and actions.|Navigation et actions indigo.
Executive Graphite|Graphite direction
Neutral greys that let the figures stand out.|Des gris neutres qui mettent les chiffres en valeur.
High Contrast|Contraste élevé
Black borders and stronger text.|Bordures noires et texte renforcé.
Light or dark|Clair ou sombre
Applies to every theme.|S’applique à tous les thèmes.
Same as this device|Comme cet appareil
Changes the whole application: navigation, buttons, tables, forms, charts and messages. Staff, AI, waiting and urgent keep the same colours.|Change toute l’application : navigation, boutons, tableaux, formulaires, graphiques et messages. Personnel, IA, attente et urgence gardent les mêmes couleurs.
0 means no budget.|0 signifie aucun budget.
1 available|1 disponible
1 disponibles|1 disponible
1. Add this key to your authenticator app|1. Ajoutez cette clé à votre application d’authentification
2. Enter the code the app shows|2. Saisissez le code affiché par l’application
A chat can send 15 messages a minute. An address can start 10 chats an hour.|Un chat peut envoyer 15 messages par minute. Une adresse peut ouvrir 10 chats par heure.
A patient is added with the first message.|Un patient est ajouté dès son premier message.
A patient is waiting for staff|Un patient attend le personnel
A person who can approve prices must check this.|Une personne autorisée à approuver les tarifs doit vérifier.
A second person must approve the price before it is used.|Une deuxième personne doit approuver le tarif avant son utilisation.
A second person will check it.|Une deuxième personne va le vérifier.
AI & Automation|IA et automatisation
AI Administrator|Administrateur IA
AI Agents|Agents IA
AI and knowledge|IA et connaissances
AI assistant|Assistant IA
AI assistant alone|Assistant IA seul
AI assistant and staff, by day|Assistant IA et personnel, par jour
AI assistant or hospital staff|Assistant IA ou personnel de l’hôpital
AI cost (USD)|Coût IA (USD)
AI cost each day|Coût IA par jour
AI cost only|Coût IA seul
AI cost, last 30 days|Coût IA, 30 derniers jours
AI helped|Aide de l’IA
AI model|Modèle IA
AI not confident|IA pas assez sûre
AI provider|Fournisseur IA
AI replies|Réponses de l’IA
AI replies are off. Staff must answer every new conversation.|Les réponses de l’IA sont désactivées. Le personnel doit répondre à chaque nouvelle conversation.
AI replies are on|Les réponses de l’IA sont activées
AI replies in a conversation|Réponses de l’IA par conversation
AI responses|Réponses de l’IA
APT-3186 is now on Wednesday at 14:45.|APT-3186 est maintenant prévu mercredi à 14:45.
Access|Accès
Account activated|Compte activé
Account deactivated|Compte désactivé
Accounts|Comptes
Action
Actions
Actions by staff and the system appear here.|Les actions du personnel et du système apparaissent ici.
Activate|Activer
Active|Actif
Activity|Activité
Activity for this patient appears here.|L’activité de ce patient apparaît ici.
Activity report|Rapport d’activité
Add a department to each account.|Ajoutez un service à chaque compte.
Add a provider to use a real AI model.|Ajoutez un fournisseur pour utiliser un vrai modèle IA.
Add a referral when a doctor or partner sends a patient.|Ajoutez une orientation quand un médecin ou un partenaire envoie un patient.
Add a tag|Ajouter une étiquette
Add chat to the website|Ajouter le chat au site web
Add document|Ajouter un document
Add note|Ajouter la note
Add opening hours, services and common questions.|Ajoutez les horaires, les services et les questions fréquentes.
Add price|Ajouter un tarif
Add provider|Ajouter un fournisseur
Add referral|Ajouter l’orientation
Add service|Ajouter un service
Add tag|Ajouter
Add the first service and its price.|Ajoutez le premier service et son tarif.
Add times|Ajouter des créneaux
Add times, or choose another week.|Ajoutez des créneaux ou choisissez une autre semaine.
Added|Ajouté le
Address|Adresse
Administration
Advice for this person|Conseils pour cette personne
After a conversation is resolved|Après la résolution d’une conversation
After an examination|Après un examen
Agent
Agents
Agents are created when the system is installed.|Les agents sont créés à l’installation du système.
Ai manage|IA : gérer
Ai playground|IA : tester
Ai view|IA : consulter
Alert at (% of budget)|Alerte à (% du budget)
All|Tout
All actions|Toutes les actions
All channels|Tous les canaux
All data is exported and encrypted. This can take a minute.|Toutes les données sont exportées et chiffrées. Cela peut prendre une minute.
All departments|Tous les services
All pages|Toutes les pages
All records|Toutes les données
All statuses|Tous les statuts
All time|Depuis le début
All time, {n} responses|Depuis le début, {n} réponses
Amazon Bedrock
Amount (FCFA)|Montant (FCFA)
An IT administrator sets these on the server, then restarts it.|Un administrateur informatique les configure sur le serveur, puis le redémarre.
An inactive agent does not answer patients.|Un agent inactif ne répond pas aux patients.
Analyse new conversations|Analyser les nouvelles conversations
Analytics|Analyses
Announces Saturday appointments for children.|Annonce les rendez-vous du samedi pour les enfants.
Annual|Par an
Another member of staff is answering this patient.|Un autre membre du personnel répond à ce patient.
Answers|Réponses
Answers need at least one conversation.|Il faut au moins une conversation pour répondre.
Answers questions about screening events.|Répond aux questions sur les dépistages.
Answers use the same figures as the reports. No AI model is involved.|Les réponses utilisent les mêmes chiffres que les rapports. Aucun modèle IA n’intervient.
Anthropic
Any|Toutes
Any 6 digits work in this prototype.|6 chiffres au choix suffisent dans ce prototype.
Any password works in this prototype.|Tout mot de passe fonctionne dans ce prototype.
Appointment|Rendez-vous
Appointment Officer|Chargé des rendez-vous
Appointment booked|Rendez-vous réservé
Appointment booked.|Rendez-vous réservé.
Appointment cancelled|Rendez-vous annulé
Appointment confirmed|Rendez-vous confirmé
Appointment marked as missed|Rendez-vous marqué comme manqué
Appointment moved|Rendez-vous déplacé
Appointment reminder|Rappel de rendez-vous
Appointment reminders|Rappels de rendez-vous
Appointments|Rendez-vous
Appointments and tickets|Rendez-vous et tickets
Appointments booked|Rendez-vous réservés
Appointments cancelled|Rendez-vous annulés
Appointments created in this period that are still booked.|Rendez-vous créés sur cette période et toujours réservés.
Appointments manage|Rendez-vous : gérer
Appointments view|Rendez-vous : consulter
Approval|Approbation
Approve|Approuver
Approve this broadcast?|Approuver cette diffusion ?
Approve this campaign?|Approuver cette campagne ?
Approve this newsletter?|Approuver cette lettre ?
Approve this price?|Approuver ce tarif ?
Approved|Approuvé
Approved a price|A approuvé un tarif
Approved campaigns can be scheduled.|Les campagnes approuvées peuvent être planifiées.
Archive|Archiver
Archived|Archivé
Ask|Demander
Ask a question|Poser une question
Ask a question to see the matching passages.|Posez une question pour voir les passages correspondants.
Ask an administrator if you need access.|Demandez l’accès à un administrateur si nécessaire.
Ask an administrator to change your name, email or role.|Demandez à un administrateur de modifier votre nom, e-mail ou rôle.
Ask for more detail|Demander une précision
Asked for a person|A demandé une personne
Asks for a rating from 1 to 5 when a conversation is resolved.|Demande une note de 1 à 5 quand une conversation est résolue.
Assign to me|M’attribuer
Assigned to|Attribué à
Assigned to Demo Agent One|Attribué à Demo Agent One
At least 10 characters, with a capital letter and a number.|Au moins 10 caractères, avec une majuscule et un chiffre.
Attended|Présent
Audit Logs|Journal d’audit
Audit view|Audit : consulter
Auditor|Auditeur
Automatic messages|Messages automatiques
Automatic replies|Réponses automatiques
Automation|Automatisation
Automation scheduler|Planificateur automatique
Availability updated|Disponibilité mise à jour
Available|Disponible
Available now|Disponibles maintenant
Available staff first|Personnel disponible en premier
Available times|Créneaux disponibles
Average confidence|Confiance moyenne
Average conversations started in each hour, WAT|Moyenne des conversations ouvertes par heure, heure du Cameroun
Average rating|Note moyenne
Average score|Score moyen
Average time from the first message of a patient to the first reply.|Temps moyen entre le premier message d’un patient et la première réponse.
Average, all channels|Moyenne, tous les canaux
Average, this channel|Moyenne, ce canal
Away|Absent
Azure
BI Assistant|Assistant BI
Back|Retour
Back to conversation|Retour à la conversation
Back to conversations|Retour aux conversations
Back to draft|Remettre en brouillon
Backup|Sauvegarde
Backup complete|Sauvegarde terminée
Backup created|Sauvegarde créée
Backup files|Fichiers de sauvegarde
Backup verified|Sauvegarde vérifiée
Backups|Sauvegardes
Backups are not yet made on a schedule or copied to another place. Restoring is done by IT on the server.|Les sauvegardes ne sont pas encore planifiées ni copiées ailleurs. L’équipe informatique effectue la restauration sur le serveur.
Backups kept|Sauvegardes conservées
Between 0.2 and 0.95. Below this level, the assistant asks a question, then passes the patient to staff.|Entre 0,2 et 0,95. En dessous, l’assistant pose une question, puis transmet le patient au personnel.
Blank|Vide
Blurred vision for six months|Vision floue depuis six mois
Book an appointment|Réserver un rendez-vous
Book appointment|Réserver un rendez-vous
Book this time|Réserver ce créneau
Booked|Réservé
Booked by|Réservé par
Booked or completed|Réservées ou terminées
Broadcast approved|Diffusion approuvée
Broadcast created|Diffusion créée
Broadcast name|Nom de la diffusion
Broadcasts|Diffusions
Budget saved|Budget enregistré
Budget this month|Budget du mois
Busiest hours|Heures les plus chargées
Busy|Occupé
Busy or on a call|Occupés ou en appel
By channel|Par canal
By stage|Par étape
By start date in UTC. Today is still in progress.|Selon la date de début en UTC. La journée est en cours.
CSV downloaded|CSV téléchargé
Calculate again|Recalculer
Call ended|Appel terminé
Call history|Historique des appels
Call simulator|Simulateur d’appel
Call transcript|Transcription de l’appel
Caller|Appelant
Caller hung up|L’appelant a raccroché
Caller number|Numéro de l’appelant
Calls|Appels
Calls are simulated|Les appels sont simulés
Calls are simulated.|Les appels sont simulés.
Campaign created|Campagne créée
Campaign name|Nom de la campagne
Campaign updated|Campagne mise à jour
Campaigns|Campagnes
Campaigns can be prepared and approved here. Sending is not available yet.|Vous pouvez préparer et approuver des campagnes ici. L’envoi n’est pas encore disponible.
Cancel|Annuler
Cancel broadcast|Annuler la diffusion
Cancel campaign|Annuler la campagne
Cancel this broadcast?|Annuler cette diffusion ?
Cancel this campaign?|Annuler cette campagne ?
A cancelled campaign cannot be started again.|Une campagne annulée ne peut pas être relancée.
A cancelled broadcast cannot be started again.|Une diffusion annulée ne peut pas être relancée.
Campaign cancelled|Campagne annulée
Broadcast cancelled|Diffusion annulée
Retire|Retirer
Retired|Retiré
Retire this price?|Retirer ce tarif ?
The AI assistant will stop quoting it.|L’assistant IA cessera de le citer.
Price retired|Tarif retiré
Save assumptions|Enregistrer les hypothèses
Assumptions saved|Hypothèses enregistrées
Cancel appointment|Annuler le rendez-vous
Cancel this appointment?|Annuler ce rendez-vous ?
Cancelled|Annulé
Cataract|Cataracte
Cataract aftercare series|Série de suivi après cataracte
Cataract surgery guide|Guide de la chirurgie de la cataracte
Cataract surgery guide, version 6|Guide de la chirurgie de la cataracte, version 6
Cataract surgery price|Prix de l’opération de la cataracte
Category|Catégorie
Change of appointment|Changement de rendez-vous
Change role|Changer le rôle
Change status|Changer le statut
Change the role of this user?|Changer le rôle de cet utilisateur ?
Change the status of this document?|Changer le statut de ce document ?
Changed a role|A changé un rôle
Changes records|Modifie des données
Channel|Canal
Chat language|Langue du chat
Check now|Vérifier maintenant
Check the address, or choose a page from the menu.|Vérifiez l’adresse ou choisissez une page dans le menu.
Check the connection, then try again.|Vérifiez la connexion, puis réessayez.
Check the format.|Vérifiez le format.
Checked just now|Vérifié à l’instant
Checksum|Empreinte
Child|Enfant
Choose a campaign to see its details.|Choisissez une campagne pour voir ses détails.
Choose a conversation|Choisissez une conversation
Choose a document to read it.|Choisissez un document pour le lire.
Choose a longer period or another channel.|Choisissez une période plus longue ou un autre canal.
Choose a longer period.|Choisissez une période plus longue.
Choose a patient to see the full record.|Choisissez un patient pour voir son dossier complet.
Choose a question to see the answer here.|Choisissez une question pour voir la réponse ici.
Choose a template.|Choisissez un modèle.
Choose a time|Choisissez un créneau
Choose a workflow to see its steps.|Choisissez un processus pour voir ses étapes.
Choose an agent to see its settings.|Choisissez un agent pour voir ses réglages.
Choose an evaluation to see each score.|Choisissez une évaluation pour voir chaque note.
Clear|Effacer
Clear writing|Rédaction claire
Clicked|Cliqués
Close|Fermer
Closed|Fermé
Cloud provider A|Fournisseur cloud A
Code
Code copied|Code copié
Codes and reminders|Codes et rappels
Collapse menu|Réduire le menu
Collect open complaints|Réunir les réclamations ouvertes
Comment added|Commentaire ajouté
Comments appear after the first survey.|Les commentaires apparaissent après la première enquête.
Compared with the 30 days before. Updated 14:10 WAT.|Par rapport aux 30 jours précédents. Mis à jour à 14:10, heure du Cameroun.
Compatible server|Serveur compatible
Complaint|Réclamation
Complaint assigned to you|Réclamation qui vous est attribuée
Complaint status|Statut de la réclamation
Complaint updates|Suivi des réclamations
Complaints|Réclamations
Complaints and enquiries appear here.|Les réclamations et demandes apparaissent ici.
Completed|Terminé
Conference|Conférence
Confidence|Confiance
Confirm booking|Confirmer la réservation
Confirm new time|Confirmer le nouveau créneau
Confirmed|Confirmé
Connected|Connecté
Consent|Consentement
Consultation
Contact Centre|Centre de contact
Contact Centre Agent|Agent du centre de contact
Contact Centre Agent to Appointment Officer|D’Agent du centre de contact à Chargé des rendez-vous
Contact Centre Manager|Responsable du centre de contact
Contact Centre Supervisor|Superviseur du centre de contact
Contacted|Contacté
Contacts
Contacts view|Contacts : consulter
Content|Contenu
Continue|Continuer
Controls every automatic reply, on every channel.|Contrôle toutes les réponses automatiques, sur tous les canaux.
Conversation
Conversation resolved|Conversation résolue
Conversation with {n}|Conversation avec {n}
Conversations
Conversations analysed|Conversations analysées
Conversations answered by the AI assistant, with no escalation and no reply from staff.|Conversations traitées par l’assistant IA, sans escalade ni réponse du personnel.
Conversations each day|Conversations par jour
Conversations each day, last 14 days|Conversations par jour, 14 derniers jours
Conversations reply|Conversations : répondre
Conversations view|Conversations : consulter
Conversations with at least one escalation. One conversation can have several.|Conversations avec au moins une escalade. Une conversation peut en avoir plusieurs.
Conversations with this priority will have no reply target.|Les conversations de cette priorité n’auront plus d’objectif de réponse.
Conversations, appointments and tickets, newest first.|Conversations, rendez-vous et tickets, du plus récent au plus ancien.
Copied|Copié
Copied from WhatsApp. Templates are written and approved there.|Copiés depuis WhatsApp, où les modèles sont rédigés et approuvés.
Copy code|Copier le code
Copy the exact name from the provider.|Copiez le nom exact donné par le fournisseur.
Copying is blocked. Select the code and copy it.|La copie est bloquée. Sélectionnez le code et copiez-le.
Correct information|Informations exactes
Cost simulator|Simulateur de coûts
Costs|Coûts
Costs calculated|Coûts calculés
Costs view|Coûts : consulter
Count working hours only|Compter seulement les heures de travail
Cover by department|Couverture par service
Create|Créer
Create a backup now?|Créer une sauvegarde maintenant ?
Create a ticket if there is no reply|Créer un ticket sans réponse du patient
Create accounts in Users & Roles.|Créez des comptes dans Utilisateurs et rôles.
Create an account for each member of staff.|Créez un compte pour chaque membre du personnel.
Create backup|Créer la sauvegarde
Create backup now|Créer une sauvegarde
Create broadcast|Créer la diffusion
Create campaign|Créer la campagne
Create complaint|Créer une réclamation
Create event|Créer l’événement
Create one to handle a repeated task.|Créez-en un pour gérer une tâche répétée.
Create policy|Créer la règle
Create the first backup now.|Créez la première sauvegarde maintenant.
Create ticket|Créer le ticket
Create user|Créer un utilisateur
Create workflow|Créer le processus
Created|Créé
Created a backup|A créé une sauvegarde
Creativity (0 to 1)|Créativité (0 à 1)
Ctrl + Enter to send|Ctrl + Entrée pour envoyer
Currency|Devise
Current settings|Réglages actuels
Daily|Par jour
Dark|Sombre
Dashboard view|Tableau de bord : consulter
Database|Base de données
Date
Day|Jour
Day and night|Jour et nuit
Deactivate|Désactiver
Deactivate this account?|Désactiver ce compte ?
December news|Actualités de décembre
Default|Par défaut
Default language|Langue par défaut
Default provider|Fournisseur par défaut
Default provider changed|Fournisseur par défaut modifié
Delete|Supprimer
Delete this policy?|Supprimer cette règle ?
Delivered|Remis
Demo|Démo
Demo Agent One
Demo Agent Three
Demo Agent Two
Demo Agent Two asked for your help with a payment question.|Demo Agent Two demande votre aide pour une question de paiement.
Demo Patient D reports sudden loss of vision.|Demo Patient D signale une perte soudaine de la vision.
Demo Patient K asked for a person.|Demo Patient K a demandé une personne.
Demo SMS outbox|SMS de démonstration
Demo data|Données de démo
Demo model|Modèle de démo
Demo text
Department|Service
Department Manager|Chef de service
Description
Details|Détails
Diabetic eye check day|Journée de dépistage diabète et vision
Diagnostic
Directions|Itinéraire
Disputed|Contesté
Doctor|Médecin
Document
Document updated|Document mis à jour
Documents
Done|Terminé
Draft|Brouillon
Draft price saved|Tarif enregistré en brouillon
Draft saved|Brouillon enregistré
Due|Échéance
Duration|Durée
EHR integration|Intégration du dossier patient
Each conversation|Par conversation
Each one handles a type of request.|Chacun traite un type de demande.
Earlier|Plus tôt
Edit|Modifier
Edit newsletter|Modifier la lettre
Edit policy|Modifier la règle
Education|Éducation
Email|E-mail
Email delivery needs a mail server. Until it is set up, newsletters can be written and approved but not sent.|L’envoi d’e-mails nécessite un serveur de messagerie. En attendant, les lettres peuvent être rédigées et approuvées, mais pas envoyées.
Emergencies|Urgences
Emergencies, medical questions and requests for a person always go to staff.|Les urgences, les questions médicales et les demandes de parler à une personne vont toujours au personnel.
Emergency|Urgence
Emergency message in English|Message d’urgence en anglais
Emergency message in French|Message d’urgence en français
Emergency rule|Règle d’urgence
Empathy|Empathie
Empty|Vide
Enabled|Activé
Encrypted backup created|Sauvegarde chiffrée créée
Encrypted copies of the data|Copies chiffrées des données
Encrypted. Verify a file to be sure it can be restored.|Chiffrés. Vérifiez un fichier pour être sûr de pouvoir le restaurer.
End date|Date de fin
English|Anglais
Enquiry|Demande
Enter a number in the allowed range.|Saisissez un nombre dans les limites autorisées.
Enter a value.|Saisissez une valeur.
Enter more characters.|Saisissez plus de caractères.
Enter the name only, never the key. Example: PROVIDER_KEY|Saisissez seulement le nom, jamais la clé. Exemple : PROVIDER_KEY
Enter your code|Saisissez votre code
Error|Erreur
Escalated|Escaladé
Escalation|Escalade
Estimate|Estimation
Estimate, {x}|Estimation, {x}
Estimated AI cost|Coût IA estimé
Evaluation submitted|Évaluation envoyée
Evaluations|Évaluations
Event created|Événement créé
Event name|Nom de l’événement
Events|Événements
Every Monday at 07:00|Chaque lundi à 07:00
Every Monday, send the open complaints to the manager.|Chaque lundi, envoyer les réclamations ouvertes au responsable.
Every price is approved.|Tous les tarifs sont approuvés.
Everything so far|Historique complet
Everything that is connected is working.|Tout ce qui est connecté fonctionne.
Example prices|Prix d’exemple
Example: insurance, follow-up|Exemple : assurance, suivi
Example: which channels do patients use?|Exemple : quels canaux les patients utilisent-ils ?
Example: wrong answers reported|Exemple : mauvaises réponses signalées
Export CSV|Exporter en CSV
Extra emergency patterns|Expressions d’urgence supplémentaires
Eye health|Santé des yeux
FCFA
FCFA for 1 USD|FCFA pour 1 USD
Failed|Échec
Failed sign-in|Échec de connexion
Failed vision screening|Dépistage visuel non concluant
Feedback|Avis des patients
Figures appear after the first conversation.|Les chiffres apparaissent après la première conversation.
File|Fichier
Finance Manager|Responsable financier
Find the subject|Trouver le sujet
Finds, books, moves and cancels appointments.|Trouve, réserve, déplace et annule des rendez-vous.
Finished calls appear here.|Les appels terminés apparaissent ici.
First reply|Première réponse
First reply (minutes)|Première réponse (minutes)
Fixed|Fixe
Follow up|Suivi
Follow-up and cost|Suivi et coût
For|Pour
For each conversation|Par conversation
Four messages in the month after surgery.|Quatre messages dans le mois qui suit l’opération.
Free|Gratuit
French|Français
From another system|Depuis un autre système
From {x}|De {x}
Full|Complet
Full name|Nom complet
General consultation, 10 000 FCFA|Consultation générale, 10 000 FCFA
General information|Informations générales
General ophthalmology|Ophtalmologie générale
General question|Question générale
Get appointment|Lire un rendez-vous
Get available appointments|Chercher les créneaux
Get consultation price|Lire un tarif
Get departments|Lire les services médicaux
Get hospital services|Lire les prestations
Get patient appointments|Lire les rendez-vous du patient
Given|Donné
Gives approved prices only.|Donne uniquement les tarifs approuvés.
Gives the approved emergency message and passes the patient to staff.|Donne le message d’urgence approuvé et transmet le patient au personnel.
Glaucoma|Glaucome
Glaucoma awareness morning|Matinée d’information sur le glaucome
Glaucoma check reminder|Rappel de contrôle du glaucome
Glaucoma check, group 1|Contrôle du glaucome, groupe 1
Go to My Account|Aller à Mon compte
Go to Overview|Aller à la vue d’ensemble
Google Vertex AI
Governance|Gouvernance
Governance manage|Gouvernance : gérer
Greets patients and answers general questions.|Accueille les patients et répond aux questions générales.
Group by|Regrouper par
Grouped by 7 days, in UTC.|Regroupées par 7 jours, en UTC.
Grouped by 30 days, in UTC.|Regroupées par 30 jours, en UTC.
Handed to staff: urgent symptom. You took over at 14:05.|Transmis au personnel : symptôme urgent. Vous avez pris le relais à 14:05.
Handled by AI alone|Traitées par l’IA seule
Hang up|Raccrocher
Health view|État du système : consulter
Hide proposed analytics|Masquer les analyses proposées
High|Haute
History|Historique
Holiday hours|Horaires des fêtes
Hospital|Hôpital
Hospital contact|Coordonnées de l’hôpital
Hospital news|Actualités de l’hôpital
Hosting|Hébergement
Hosting each month (USD)|Hébergement par mois (USD)
Hours and location|Horaires et adresse
Hours before the appointment|Heures avant le rendez-vous
How careful the AI assistant is.|Le niveau de prudence de l’assistant IA.
How conversations felt|Ressenti des conversations
How do patients rate us?|Comment les patients nous notent-ils ?
How many conversations did we have?|Combien de conversations avons-nous eues ?
How much does the AI handle alone?|Que traite l’IA toute seule ?
How patients reach us|Comment les patients nous contactent
How the last reply was made|Comment la dernière réponse a été produite
How these figures are calculated|Comment ces chiffres sont calculés
I checked these prices with the provider|J’ai vérifié ces prix auprès du fournisseur
IT Administrator|Administrateur informatique
Identity|Identité
In FCFA, from daily conversations|En FCFA, selon les conversations par jour
In progress|En cours
In use|En service
Inactive|Inactif
Inbox|Messagerie
Instructions|Consignes
Insurance|Assurance
Insurance partners|Assurances partenaires
Insured|Assuré
Integrations|Intégrations
Internal|Interne
Internal comment|Commentaire interne
Internal note|Note interne
Internal procedures|Procédures internes
Invitation to the free screening day.|Invitation à la journée de dépistage gratuit.
Issabel telephone system|Téléphonie Issabel
It can be sent when the mail server is ready.|Elle pourra être envoyée quand le serveur de messagerie sera prêt.
It can then be published.|Il pourra ensuite être publié.
It can then be sent to every recipient who gave consent.|Elle pourra ensuite être envoyée à chaque destinataire ayant donné son consentement.
It must be checked again before it is used.|Il devra être vérifié de nouveau avant son utilisation.
It will write the next replies to patients.|Il rédigera les prochaines réponses aux patients.
January eye health|Santé des yeux en janvier
Key|Clé
Key figures|Chiffres clés
Keypad|Clavier
Keys stay on the server. Only the name of the setting is shown here.|Les clés restent sur le serveur. Seul le nom du réglage est affiché ici.
Knowledge Base|Base de connaissances
Knowledge Base Approver|Approbateur de la base de connaissances
Knowledge Base Manager|Responsable de la base de connaissances
Knowledge approve|Connaissances : approuver
Knowledge manage|Connaissances : gérer
Knowledge view|Connaissances : consulter
Laboratory|Laboratoire
Language|Langue
Languages|Langues
Larger type means a longer wait.|Plus le texte est grand, plus l’attente est longue.
Last 12 months|12 derniers mois
Last 30 days|30 derniers jours
Last 5 years|5 dernières années
Last 7 days|7 derniers jours
Last 90 days|90 derniers jours
Last run|Dernière exécution
Last sign-in|Dernière connexion
Last subject of each conversation|Dernier sujet de chaque conversation
Last test|Dernier test
Last verified backup|Dernière sauvegarde vérifiée
Leave empty to use the default provider.|Laissez vide pour utiliser le fournisseur par défaut.
Leave page|Quitter la page
Leave this off while the prices are examples.|Laissez désactivé tant que les prix sont des exemples.
Leave without saving?|Quitter sans enregistrer ?
Light|Clair
List|Liste
Loading|Chargement
Local server|Serveur local
Location|Lieu
Longest reply (tokens)|Réponse la plus longue (jetons)
Longest wait {n} min|Attente la plus longue : {n} min
Lost|Perdue
Low|Basse
Low priority|Priorité basse
Low values give steadier answers.|Une valeur basse donne des réponses plus stables.
Lowest confidence|Confiance minimale
MICEI clinicians must approve these messages and words before real use.|Les médecins du MICEI doivent approuver ces messages et ces mots avant toute utilisation réelle.
Main|Principal
Make default|Mettre par défaut
Make this the default provider?|En faire le fournisseur par défaut ?
Mark all as read|Tout marquer comme lu
Mark as booked|Marquer comme réservée
Mark as completed|Marquer comme terminée
Mark as contacted|Marquer comme contactée
Mark as lost|Marquer comme perdue
Mark as read|Marquer comme lu
Mark this conversation as resolved?|Marquer cette conversation comme résolue ?
Mark this referral as lost?|Marquer cette orientation comme perdue ?
Marketing
Match {n}%|Correspondance {n} %
May do|Peut faire
Medical records|Dossiers médicaux
Mention
Menu
Message
Message preview|Aperçu du message
Message sent|Message envoyé
Message templates|Modèles de messages
Message type|Type de message
Messages
Messages are simulated|Les messages sont simulés
Messages are simulated.|Les messages sont simulés.
Messages in and out|Messages reçus et envoyés
Messages not sent|Messages non envoyés
Messages with patients|Messages avec les patients
Millions
Mine|À moi
Minutes in a call|Minutes par appel
Missed appointment follow-up|Suivi des rendez-vous manqués
Missed calls, handling time and waiting time|Appels manqués, temps de traitement et temps d’attente
Mixed|Mitigé
Mode
Model|Modèle
Monthly|Par mois
Monthly budget (USD)|Budget mensuel (USD)
More|Plus
Moved an appointment|A déplacé un rendez-vous
Moved to Wednesday at 14:45|Déplacé à mercredi 14:45
My Account|Mon compte
Name|Nom
Name in English|Nom en anglais
Name in French|Nom en français
Name of the key setting|Nom du réglage de la clé
Name or phone|Nom ou téléphone
Needed to turn off two-step sign-in.|Nécessaire pour désactiver la connexion en deux étapes.
Needed when the patient has not written in the last 24 hours.|Nécessaire si le patient n’a pas écrit depuis 24 heures.
Needs attention|À surveiller
Needs template|Modèle requis
Negative|Négatif
Negative conversations appear here.|Les conversations négatives apparaissent ici.
Negative conversations to read|Conversations négatives à lire
Neutral|Neutre
Never|Jamais
New|Nouveau
New alerts about patients and tickets appear here.|Les nouvelles alertes sur les patients et les tickets apparaissent ici.
New appointment|Nouveau rendez-vous
New broadcast|Nouvelle diffusion
New campaign|Nouvelle campagne
New contact created|Nouveau contact créé
New conversations that need staff will appear here.|Les nouvelles conversations qui demandent le personnel apparaîtront ici.
New evaluation|Nouvelle évaluation
New event|Nouvel événement
New messages from patients will appear here.|Les nouveaux messages des patients apparaîtront ici.
New newsletter|Nouvelle lettre
New paediatric clinic|Nouvelle consultation pédiatrique
New paediatric clinic hours|Nouveaux horaires de pédiatrie
New patient welcome|Accueil des nouveaux patients
New policy|Nouvelle règle
New prices appear here.|Les nouveaux tarifs apparaissent ici.
New referral|Nouvelle orientation
New services|Nouveaux services
New session|Nouvelle session
New ticket|Nouveau ticket
New version saved|Nouvelle version enregistrée
New workflow|Nouveau processus
Newest first. Records cannot be changed or deleted.|Du plus récent au plus ancien. Les entrées ne peuvent être ni modifiées ni supprimées.
Newsletter saved|Lettre enregistrée
Newsletter updated|Lettre mise à jour
Newsletters|Lettres d’information
Newsletters and messages|Lettres d’information et messages
Next|Suivant
Next due first.|Prochaines échéances en premier.
Next week|Semaine suivante
No|Non
No accounts|Aucun compte
No activity in this period|Aucune activité sur cette période
No activity matches your search.|Aucune activité ne correspond à votre recherche.
No activity recorded|Aucune activité enregistrée
No activity recorded for this patient.|Aucune activité enregistrée pour ce patient.
No agent selected|Aucun agent sélectionné
No agents|Aucun agent
No answer|Pas de réponse
No appointments|Aucun rendez-vous
No appointments with this status.|Aucun rendez-vous avec ce statut.
No automatic reply is sent. New messages wait for staff.|Aucune réponse automatique n’est envoyée. Les nouveaux messages attendent le personnel.
No backup verified in the last 24 hours|Aucune sauvegarde vérifiée depuis 24 heures
No backups yet|Aucune sauvegarde
No broadcasts yet|Aucune diffusion
No budget is set.|Aucun budget défini.
No calls yet|Aucun appel
No campaign selected|Aucune campagne sélectionnée
No campaigns with this status.|Aucune campagne avec ce statut.
No campaigns yet|Aucune campagne
No checks yet|Aucune vérification
No comment|Pas de commentaire
No comments yet|Aucun commentaire
No conversations|Aucune conversation
No conversations in this period|Aucune conversation sur cette période
No document selected|Aucun document sélectionné
No documents with this status.|Aucun document avec ce statut.
No documents yet|Aucun document
No earlier appointments or tickets.|Aucun rendez-vous ni ticket antérieur.
No evaluation selected|Aucune évaluation sélectionnée
No evaluations yet|Aucune évaluation
No events with this status.|Aucun événement avec ce statut.
No events yet|Aucun événement
No figures yet|Aucun chiffre
No messages|Aucun message
No new conversations to analyse|Aucune nouvelle conversation à analyser
No newsletters yet|Aucune lettre
No one available|Personne de disponible
No one is waiting|Personne n’attend
No patient linked|Aucun patient lié
No patient matches your search.|Aucun patient ne correspond à votre recherche.
No patient selected|Aucun patient sélectionné
No patients yet|Aucun patient
No permission|Accès refusé
No price yet|Pas encore de tarif
No providers|Aucun fournisseur
No published document matches. The AI assistant would ask the patient to say more, then pass them to staff.|Aucun document publié ne correspond. L’assistant IA demanderait des précisions, puis transmettrait le patient au personnel.
No ratings yet|Aucune note
No referrals yet|Aucune orientation
No reply targets yet|Aucun objectif de réponse
No services yet|Aucun service
No show|Absent
No staff accounts|Aucun compte du personnel
No steps are recorded for this workflow.|Aucune étape n’est enregistrée pour ce processus.
No templates copied yet|Aucun modèle copié
No tickets|Aucun ticket
No tickets with this status.|Aucun ticket avec ce statut.
No times|Aucun créneau
No times available|Aucun créneau disponible
No unread notifications.|Aucune notification non lue.
No workflow selected|Aucun processus sélectionné
No workflows yet|Aucun processus
Nobody yet|Personne pour l’instant
None|Aucun
Normal|Normale
Not allowed|Non autorisé
Not asked yet|Pas encore demandé
Not available|Non disponible
Not connected|Non connecté
Not in this report yet|Pas encore dans ce rapport
Not measured yet|Pas encore mesuré
Not needed|Non nécessaire
Not sent. WhatsApp did not accept it.|Non envoyé. WhatsApp l’a refusé.
Not set|Non défini
Not set up|Non configuré
Not tested|Non testé
Not verified|Non vérifié
Nothing here reaches a patient or counts in the reports.|Rien ici n’est envoyé à un patient ni compté dans les rapports.
Nothing is sent.|Rien n’est envoyé.
Nothing matches your search.|Aucun résultat pour votre recherche.
Nothing sent yet|Rien d’envoyé
Nothing to approve|Rien à approuver
Nothing to preview|Rien à afficher
Nothing to read|Rien à lire
Nothing to show yet|Rien à afficher pour l’instant
Nothing yet|Rien pour l’instant
Notifications
Notify the manager|Prévenir le responsable
Now|Actuellement
Off|Désactivé
Offline|Hors ligne
On|Activé
On a call|En appel
On a schedule|À heures fixes
One regular expression on each line, in lower case, without accents.|Une expression régulière par ligne, en minuscules, sans accents.
One time|Ponctuelle
Only approved templates can be used.|Seuls les modèles approuvés peuvent être utilisés.
Only staff can see this note|Seul le personnel voit cette note
Only the subject has a French version.|Seul l’objet existe en français.
Open|Ouvert
Open#verb|Ouvrir
Read#verb|Lire
Overview#tab|Accueil
6 d 4 h|6 j 4 h
{n} day|{n} jour
MB|Mo
Open conversation|Ouvrir la conversation
Open full record|Ouvrir le dossier complet
Open menu|Ouvrir le menu
Open settings|Ouvrir les réglages
Open the full page|Ouvrir la page complète
Open tickets|Tickets ouverts
Open your authenticator app and enter the 6-digit code for MICEI.|Ouvrez votre application d’authentification et saisissez le code à 6 chiffres pour MICEI.
OpenAI
Opened|Ouverts
Opening hours|Horaires d’ouverture
Optical|Optique
Optional|Facultatif
Or write the content|Ou rédigez le contenu
Organisation
Organiser|Organisateur
Other|Autre
Out of 5|Sur 5
Outreach|Actions de terrain
Overdue|En retard
Overview|Vue d’ensemble
PDF, Word, Excel, PowerPoint, CSV or text, up to 15 MB. Scanned pages cannot be read.|PDF, Word, Excel, PowerPoint, CSV ou texte, 15 Mo au maximum. Les pages numérisées ne peuvent pas être lues.
Paediatrics|Pédiatrie
Page not found|Page introuvable
Page {a} of {b}|Page {a} sur {b}
Paid templates in a WhatsApp conversation|Modèles payants par conversation WhatsApp
Part|Élément
Part by voice (0 to 1)|Part par téléphone (0 à 1)
Part on WhatsApp (0 to 1)|Part sur WhatsApp (0 à 1)
Participants
Partner|Partenaire
Parts of the system|Éléments du système
Pass to staff|Transmettre au personnel
Passages
Passed to staff: urgent symptom.|Transmis au personnel : symptôme urgent.
Passing to others|Transmission aux collègues
Passed|Passé
Password|Mot de passe
Paste this before the closing body tag of each page.|Collez ceci avant la balise body fermante de chaque page.
Patient
Patient Engagement|Relation patients
Patient category|Catégorie de patient
Patient details|Fiche du patient
Patient full name|Nom complet du patient
Patient message|Message du patient
Patient ratings|Notes des patients
Patient records (EHR)|Dossiers patients (DPI)
Patient registered|Patient inscrit
Patients are told in the first message that they are talking to an AI assistant.|Dès le premier message, les patients savent qu’ils parlent à un assistant IA.
Patients only ever see public documents.|Les patients ne voient que les documents publics.
Pause|Mettre en pause
Paused|En pause
Payment|Paiement
Payment methods|Moyens de paiement
Pediatric|Pédiatrie
Pending|En attente
Pending approval|En attente d’approbation
Period|Période
Permissions are set by the system and cannot be edited here.|Les autorisations sont définies par le système et ne se modifient pas ici.
Person|Personne
Pharmacy|Pharmacie
Phone|Téléphone
Phone number|Numéro de téléphone
Places
Places at each time|Places par créneau
Plan a screening or education event.|Prévoyez un dépistage ou une séance d’information.
Planned|Prévu
Playground|Zone de test
Policy deleted|Règle supprimée
Policy name|Nom de la règle
Policy saved|Règle enregistrée
Positive|Positif
Prepare a message for a group of patients.|Préparez un message pour un groupe de patients.
Preview|Aperçu
Preview language|Langue de l’aperçu
Preview text|Texte d’aperçu
Previous|Précédent
Previous week|Semaine précédente
Price|Prix
Price approved|Tarif approuvé
Price given|Tarif communiqué
Price needs a visit|Tarif après une visite
Price per 1M tokens, in / out|Prix par million de jetons, entrée / sortie
Price type|Type de tarif
Prices|Tarifs
Prices and services|Tarifs et services
Prices checked|Prix vérifiés
Prices come only from the approved list. Answers come only from published documents.|Les tarifs viennent uniquement de la liste approuvée. Les réponses viennent uniquement des documents publiés.
Prices waiting for approval|Tarifs à approuver
Pricing approve|Tarifs : approuver
Priority|Priorité
Privacy|Confidentialité
Problems first. Checked every 15 seconds, last at 14:10.|Problèmes en premier. Vérifié toutes les 15 secondes, la dernière fois à 14:10.
Professional manner|Attitude professionnelle
Proposed analytics|Analyses proposées
Protects your account with a code from your phone.|Protège votre compte avec un code de votre téléphone.
Prototype controls|Commandes du prototype
Provider|Fournisseur
Provider added|Fournisseur ajouté
Providers|Fournisseurs
Public
Publish|Publier
Published|Publié
Published a document|A publié un document
Published documents|Documents publiés
QA|Qualité
QR code|Code QR
Quality Assurance Officer|Responsable qualité
Question
Questions you can ask|Questions possibles
Quick links|Liens rapides
Raised pressure in both eyes|Tension élevée dans les deux yeux
Rated 1 or 2|Notes de 1 ou 2
Rated 4 or 5|Notes de 4 ou 5
Ratings|Notes
Ratings appear after the first survey.|Les notes apparaissent après la première enquête.
Read|Lu
Read the conversation|Lire la conversation
Read-only Executive|Direction, lecture seule
Reads general information|Lit des informations générales
Reads patient records|Lit des données de patients
Reason|Motif
Reason for referral|Motif de l’orientation
Reason for turning AI off|Motif de la désactivation de l’IA
Received|Reçu
Reception|Accueil
Recipients|Destinataires
Record|Élément concerné
Records a complaint and gives a reference.|Enregistre une réclamation et donne une référence.
Recurring|Récurrente
Reference|Référence
Referral added|Orientation ajoutée
Referral updated|Orientation mise à jour
Referrals|Orientations
Referrals by stage|Orientations par étape
Referred by|Orienté par
Refused|Refusé
Region|Région
Region or address|Région ou adresse
Register|Inscrire
Register a patient|Inscrire un patient
Registered|Inscrit
Registered through {x}|Inscrit par {x}
Rejected|Rejeté
Reminder test|Test de rappel
Reminders and surveys appear here.|Les rappels et les enquêtes apparaissent ici.
Remove tag {x}|Retirer l’étiquette {x}
Reply due in {n} min|Réponse attendue dans {n} min
Reply only|Réponse seulement
Reply targets for each priority. The inbox shows the time left.|Objectifs de réponse pour chaque priorité. La messagerie affiche le temps restant.
Reply to patient|Répondre au patient
Reports|Rapports
Reports sent by email|Rapports envoyés par e-mail
Request refused|Demande refusée
Requests to the model|Requêtes au modèle
Required to resolve or close.|Obligatoire pour résoudre ou fermer.
Reschedule|Déplacer
Reschedule appointment|Déplacer un rendez-vous
Resolution|Résolution
Resolution (minutes)|Résolution (minutes)
Resolve|Résoudre
Resolved|Résolu
Resolved by staff|Résolues par le personnel
Resolved by you.|Résolue par vous.
Responses|Réponses
Restore as draft|Restaurer en brouillon
Restricted|Restreint
Result|Résultat
Results|Résultats
Results appear in a few seconds.|Les résultats apparaissent dans quelques secondes.
Results come from word rules, not from an AI model. Read the conversation before you act.|Les résultats viennent de règles sur les mots, pas d’un modèle IA. Lisez la conversation avant d’agir.
Resume|Reprendre
Retina|Rétine
Return this patient to the AI assistant?|Rendre ce patient à l’assistant IA ?
Return to AI|Rendre à l’IA
Returned to the AI assistant.|Rendue à l’assistant IA.
Review|Vérification
Reviewed|Vérifié
Role|Rôle
Role changed|Rôle modifié
Roles|Rôles
Rules that always apply|Règles toujours appliquées
Running|En cours
Running for|En marche depuis
Runs|Exécutions
Runs every minute|S’exécute chaque minute
Rural cataract screening|Dépistage de la cataracte en zone rurale
SLA Policies|Délais de réponse
SMS
SMS gateway|Passerelle SMS
Safety check|Contrôle de sécurité
Same rows as the report below.|Mêmes lignes que le rapport ci-dessous.
Sample data. The file contains the same columns.|Données d’exemple. Le fichier contient les mêmes colonnes.
Satisfaction survey|Enquête de satisfaction
Save|Enregistrer
Save as draft|Enregistrer en brouillon
Save budget|Enregistrer le budget
Save new version|Enregistrer une nouvelle version
Saved replies|Réponses enregistrées
Say|Dire
Scheduled|Planifié
School vision screening|Dépistage visuel à l’école
Score
Score a conversation to start.|Évaluez une conversation pour commencer.
Screening|Dépistage
Search|Rechercher
Search by person or record|Rechercher une personne ou un élément
Search documents|Chercher dans les documents
Search patients or pages|Rechercher un patient ou une page
Search services|Rechercher un service
Second opinion before surgery|Deuxième avis avant une opération
Sections
See everyone in the inbox|Voir tout le monde dans la messagerie
See which documents the AI assistant would use.|Voyez quels documents l’assistant IA utiliserait.
Select a conversation|Sélectionnez une conversation
Select a patient|Sélectionnez un patient
Select a patient in the list to read and reply.|Sélectionnez un patient dans la liste pour lire et répondre.
Select a person|Sélectionnez une personne
Select a role|Sélectionnez un rôle
Select a template|Sélectionnez un modèle
Select a ticket to read its history and change its status.|Sélectionnez un ticket pour lire son historique et changer son statut.
Select a time|Sélectionnez un créneau
Send|Envoyer
Send WhatsApp message|Envoyer un message WhatsApp
Send a message to see each step.|Envoyez un message pour voir chaque étape.
Send again|Renvoyer
Send as patient|Envoyer en tant que patient
Send by SMS|Envoyer par SMS
Send on WhatsApp|Envoyer sur WhatsApp
Send on web chat|Envoyer sur le chat web
Send one approved template to a group.|Envoyez un modèle approuvé à un groupe.
Send reminders now|Envoyer les rappels
Send reply|Envoyer la réponse
Send the reminders that are due?|Envoyer les rappels prévus ?
Send welcome message|Envoyer le message d’accueil
Sends the welcome message and the privacy notice.|Envoie le message d’accueil et l’avis de confidentialité.
Sent|Envoyé
Sent on WhatsApp before each appointment.|Envoyés sur WhatsApp avant chaque rendez-vous.
Sent to|Envoyée à
Sentiment|Ressenti
Separate times with commas.|Séparez les heures par des virgules.
Series|Série
Service|Prestation
Service added|Service ajouté
Service catalogue|Catalogue des services
Services
Services & Pricing|Services et tarifs
Services and prices|Services et tarifs
Services manage|Services : gérer
Services view|Services : consulter
Set how fast staff should answer.|Définissez le délai de réponse du personnel.
Set on the server by IT. These values cannot be changed here.|Définies sur le serveur par l’équipe informatique. Ces valeurs ne se modifient pas ici.
Set up|Configurer
Settings|Réglages
Settings manage|Réglages : gérer
Settings saved|Réglages enregistrés
Setup key|Clé de configuration
Show as chart|Afficher le graphique
Show as table|Afficher le tableau
Show password|Afficher le mot de passe
Show proposed analytics|Afficher les analyses proposées
Shown after the subject in the inbox.|Affiché après l’objet dans la boîte de réception.
Sign in|Se connecter
Sign out|Se déconnecter
Sign-in|Connexion
Signed in|Connexion
Simulate a patient message|Simuler un message de patient
Simulated|Simulé
Simulated text messages appear here.|Les SMS simulés apparaissent ici.
Since the last restart|Depuis le dernier redémarrage
Size|Taille
Skip to content|Aller au contenu
Solving the problem|Résolution du problème
Source: {x}|Source : {x}
Specialist|Spécialiste
Speed|Rapidité
Spending passed your alert level.|Les dépenses dépassent votre seuil d’alerte.
Squint, child aged 4|Strabisme, enfant de 4 ans
Staff|Personnel
Staff must answer all new conversations until you turn it on again.|Le personnel devra répondre à toutes les nouvelles conversations jusqu’à la réactivation.
Standard
Start call|Démarrer l’appel
Start date|Date de début
Start with the country code.|Commencez par l’indicatif du pays.
Started|Début
Started by staff|Lancé par le personnel
Starts|Déclenchement
State|État
Status|Statut
Status changed to in progress|Statut changé : en cours
Status changed to open|Statut changé : ouvert
Step {n}|Étape {n}
Still waiting|Toujours en attente
Subject|Sujet
Subject (English)|Objet (anglais)
Subject (French)|Objet (français)
Subject: {x}|Sujet : {x}
Submit evaluation|Envoyer l’évaluation
Submit for approval|Soumettre pour approbation
Submit for review|Soumettre à vérification
Submit this campaign for approval?|Soumettre cette campagne pour approbation ?
Submit this newsletter for review?|Soumettre cette lettre à vérification ?
Send this newsletter now?|Envoyer cette lettre maintenant ?
It will be queued for immediate delivery to all eligible contacts.|Elle sera envoyée immédiatement à tous les contacts éligibles.
Scheduled for immediate delivery. The background worker will pick it up within a minute.|Envoi immédiat programmé. Le système la traitera dans la minute.
Submitted|Soumis
Super Administrator|Super administrateur
Surgery|Chirurgie
Surgery follow-up|Suivi après opération
Survey responses|Réponses aux enquêtes
Suspected retinal detachment|Suspicion de décollement de la rétine
System|Système
System Health|État du système
System health|État du système
TCK-2041 is due today at 18:00.|TCK-2041 est à traiter aujourd’hui avant 18:00.
Tag|Étiquette
Tags|Étiquettes
Take over|Prendre le relais
Take over to reply. The AI assistant stops answering when you do.|Prenez le relais pour répondre. L’assistant IA cesse alors de répondre.
Tells the patient when the status of a complaint changes.|Informe le patient quand le statut d’une réclamation change.
Template|Modèle
Templates|Modèles
Templates updated|Modèles mis à jour
Temporary password|Mot de passe provisoire
Test|Tester
Test conversation|Conversation de test
Test the answers|Tester les réponses
Text messages the demo would have sent. None left this computer.|Les SMS que la démo aurait envoyés. Aucun n’a quitté cet ordinateur.
The AI assistant answers only from published, public documents.|L’assistant IA répond uniquement à partir des documents publics publiés.
The AI assistant gives these details to patients.|L’assistant IA donne ces coordonnées aux patients.
The AI assistant handled {a} of {b} conversations alone.|L’assistant IA a traité seul {a} conversations sur {b}.
The AI assistant is answering new messages.|L’assistant IA répond aux nouveaux messages.
The AI assistant quotes approved prices only.|L’assistant IA ne cite que les tarifs approuvés.
The AI assistant will answer new messages from patients.|L’assistant IA répondra aux nouveaux messages des patients.
The AI assistant will answer the next message.|L’assistant IA répondra au prochain message.
The AI assistant will quote it to patients from its start date.|L’assistant IA le communiquera aux patients à partir de sa date de début.
The AI assistant will start to use it.|L’assistant IA commencera à l’utiliser.
The AI assistant will stop using it.|L’assistant IA cessera de l’utiliser.
The alert appears on this page only.|L’alerte apparaît uniquement sur cette page.
The average rating is {a} out of 5, from {n} responses.|La note moyenne est de {a} sur 5, pour {n} réponses.
The changes on this page will be lost.|Les modifications de cette page seront perdues.
The default provider writes every reply unless an agent uses its own model.|Le fournisseur par défaut rédige chaque réponse, sauf si un agent utilise son propre modèle.
The demo model writes the replies.|Le modèle de démo rédige les réponses.
The emergency words are standard ones. MICEI clinicians still need to approve them.|Les mots d’urgence sont standards. Les médecins du MICEI doivent encore les approuver.
The encrypted backup was created and verified.|La sauvegarde chiffrée a été créée et vérifiée.
The estimated cost is {x} for the last 30 days.|Le coût estimé est de {x} pour les 30 derniers jours.
The latest 100. Messages are simulated.|Les 100 derniers. Les messages sont simulés.
The latest are shown.|Les plus récents sont affichés.
The message tried to change the rules. It was refused.|Le message a tenté de changer les règles. Il a été refusé.
The patient|Le patient
The patient may receive a satisfaction survey.|Le patient peut recevoir une enquête de satisfaction.
The provider answered|Le fournisseur a répondu
The provider did not answer|Le fournisseur n’a pas répondu
The safety rules are always added and cannot be removed.|Les règles de sécurité sont toujours ajoutées et ne peuvent pas être retirées.
The server creates the Excel file. The prototype cannot.|Le serveur crée le fichier Excel. Le prototype ne le peut pas.
The server creates the PDF. The prototype cannot.|Le serveur crée le PDF. Le prototype ne le peut pas.
The telephone system is not connected. This page simulates calls with typed text.|Le système téléphonique n’est pas connecté. Cette page simule les appels avec du texte saisi.
The time becomes free for another patient.|Le créneau redevient libre pour un autre patient.
There is no answer for that yet. Try one of the questions in the list.|Il n’y a pas encore de réponse à cela. Essayez une des questions de la liste.
These prices are examples, not official MICEI prices.|Ces tarifs sont des exemples, pas des tarifs officiels du MICEI.
These two charts need new data from the analytics API. The values are samples and are not part of the first release.|Ces deux graphiques demandent de nouvelles données de l’API d’analyse. Les valeurs sont des exemples et ne font pas partie de la première version.
This conversation is resolved. You can still add an internal note.|Cette conversation est résolue. Vous pouvez encore ajouter une note interne.
This did not load|Le chargement a échoué
This is kept in the audit log.|Conservé dans le journal d’audit.
This is you|C’est vous
This needs WhatsApp Business access.|Un accès WhatsApp Business est nécessaire.
This person is signed out and cannot sign in again.|Cette personne est déconnectée et ne peut plus se connecter.
This tool is for testing. It is not available in production.|Cet outil sert aux tests. Il n’est pas disponible en production.
Ticket
Ticket assigned to you|Ticket qui vous est attribué
Ticket created|Ticket créé
Ticket saved|Ticket enregistré
Tickets
Tickets manage|Tickets : gérer
Tickets opened|Tickets ouverts
Tickets resolved|Tickets résolus
Tickets view|Tickets : consulter
Time|Heure
Time to resolve a complaint (hours)|Délai de résolution d’une réclamation (heures)
Time zone|Fuseau horaire
Times|Heures
Times added|Créneaux ajoutés
Times are in Cameroon local time.|Heures locales du Cameroun.
Title|Titre
Today|Aujourd’hui
Token use multiplied by the prices entered for each provider.|Jetons utilisés multipliés par les prix saisis pour chaque fournisseur.
Tokens in and out|Jetons en entrée et en sortie
Tokens in for each reply|Jetons en entrée par réponse
Tokens out for each reply|Jetons en sortie par réponse
Took over a conversation|A pris le relais d’une conversation
Took over from the AI assistant|A pris le relais de l’assistant IA
Tools used|Outils utilisés
Total FCFA
Total USD
Total referrals|Total des orientations
Transferred|Transférée
Treatments|Traitements
Try again|Réessayer
Turn off AI replies|Désactiver les réponses de l’IA
Turn off every AI reply now?|Désactiver maintenant toutes les réponses de l’IA ?
Turn off to count all day and night.|Désactivez pour compter jour et nuit.
Turn off two-step sign-in|Désactiver la connexion en deux étapes
Turn off website chat|Désactiver le chat du site
Turn off website chat?|Désactiver le chat du site ?
Turn on|Activer
Turn on AI replies|Activer les réponses de l’IA
Turn on AI replies?|Activer les réponses de l’IA ?
Turn on website chat|Activer le chat du site
Turn on website chat?|Activer le chat du site ?
Turns|Échanges
Two-step sign-in|Connexion en deux étapes
Two-step sign-in is off|Connexion en deux étapes désactivée
Two-step sign-in is on|Connexion en deux étapes activée
Two-step sign-in used|Connexion en deux étapes utilisée
Type
USD for each template|USD par modèle
USD for each voice minute|USD par minute d’appel
USD per 1M tokens in|USD par million de jetons en entrée
USD per 1M tokens out|USD par million de jetons en sortie
Uncertain|Incertain
Under review|En vérification
Unknown|Inconnu
Unread|Non lues
Up to five values, separated by commas. Example: 24, 2|Cinq valeurs au maximum, séparées par des virgules. Exemple : 24, 2
Update templates|Actualiser les modèles
Updated|Mis à jour
Updated 14:10 WAT.|Mis à jour à 14:10, heure du Cameroun.
Urgent
Urgent symptom|Symptôme urgent
Urgent symptoms|Symptômes urgents
Use a tool|Utiliser un outil
Use dark theme|Utiliser le thème sombre
Use light theme|Utiliser le thème clair
Use of the knowledge base|Utilisation de la base de connaissances
Use the public address of this platform, and add the website to the list of allowed origins.|Utilisez l’adresse publique de cette plateforme et ajoutez le site à la liste des origines autorisées.
Use this when the patient cannot be reached or chose another hospital.|À utiliser si le patient est injoignable ou a choisi un autre hôpital.
Used when the language of a message is not clear.|Utilisée quand la langue d’un message n’est pas claire.
User created|Utilisateur créé
Users|Utilisateurs
Users & Roles|Utilisateurs et rôles
Users manage|Utilisateurs : gérer
Uses the default provider|Utilise le fournisseur par défaut
Uses the standard message|Utilise le message standard
Utility|Utilitaire
Vaccination
Valid from|Valable à partir du
Verified|Vérifié
Verified today|Vérifiée aujourd’hui
Verify|Vérifier
Version history|Historique des versions
Version {n}
Version {n}. Every change creates a new version.|Version {n}. Chaque modification crée une nouvelle version.
Viewing, cancelling or moving an appointment is passed to staff.|La consultation, l’annulation ou le déplacement d’un rendez-vous est transmis au personnel.
Views|Vues
Visitors accept the privacy notice before their first message.|Les visiteurs acceptent l’avis de confidentialité avant leur premier message.
Visitors can write to you from the hospital website.|Les visiteurs peuvent vous écrire depuis le site de l’hôpital.
Visitors see a message that chat is not available.|Les visiteurs voient que le chat n’est pas disponible.
Visitors will be able to start a chat now.|Les visiteurs pourront ouvrir un chat immédiatement.
Visitors will not be able to start a chat.|Les visiteurs ne pourront plus ouvrir de chat.
Voice|Téléphone
Voice / Issabel PBX|Téléphonie / Issabel
Voice call quality, average handling time and system availability.|Qualité des appels, temps moyen de traitement et disponibilité du système.
Voice calls|Appels téléphoniques
Wait 2 hours|Attendre 2 heures
Waiting|En attente
Waiting for approval|À approuver
Waiting for first contact|En attente du premier contact
Waiting for review|À vérifier
Waiting for staff|En attente du personnel
Waiting for the API specification|En attente des spécifications de l’API
Waiting for the API specification.|En attente des spécifications de l’API.
Waiting time|Temps d’attente
Web Chat|Chat web
Web chat|Chat web
Website|Site web
Website chat|Chat du site web
Website code|Code du site web
Week of {x}|Semaine du {x}
Weekly|Par semaine
Weekly complaint summary|Résumé hebdomadaire des réclamations
What did the AI cost?|Combien l’IA a-t-elle coûté ?
What each month would cost at different volumes|Le coût mensuel selon le volume
What is needed|Éléments nécessaires
What patients ask about|Ce que demandent les patients
What patients say|Ce que disent les patients
What the caller says|Ce que dit l’appelant
What the patient writes|Ce qu’écrit le patient
What they can see and do changes at once.|Ses accès changent immédiatement.
What this agent may do|Ce que cet agent peut faire
What visitors see|Ce que voient les visiteurs
What was sent|Messages envoyés
WhatsApp
WhatsApp Business
WhatsApp Cloud API
WhatsApp access|Accès WhatsApp
WhatsApp is not connected, so they will be simulated.|WhatsApp n’est pas connecté : ils seront simulés.
WhatsApp is not connected. Broadcasts are simulated and reach nobody.|WhatsApp n’est pas connecté. Les diffusions sont simulées et n’atteignent personne.
WhatsApp is used most, with {p} of conversations.|WhatsApp est le plus utilisé, avec {p} des conversations.
WhatsApp messages|Messages WhatsApp
WhatsApp template|Modèle WhatsApp
When|Quand
When an appointment is marked as missed, write to the patient and offer a new time.|Quand un rendez-vous est manqué, écrire au patient et proposer un nouveau créneau.
When something happens|Lors d’un événement
Which channels do patients use?|Quels canaux les patients utilisent-ils ?
Who can take a conversation now|Qui peut prendre une conversation maintenant
Who handled the conversation|Qui a traité la conversation
Why conversations reach staff|Pourquoi les conversations arrivent au personnel
Why do conversations reach staff?|Pourquoi les conversations arrivent-elles au personnel ?
With staff|Avec le personnel
With you|Avec vous
Work done by each member of staff|Travail de chaque membre du personnel
Workflow created|Processus créé
Workflow name|Nom du processus
Workflow updated|Processus mis à jour
Workflows|Processus
Workforce|Équipe
Working|Fonctionne
Working hours only|Heures de travail seulement
Workspace|Espace de travail
World Sight Day|Journée mondiale de la vue
World sight day|Journée mondiale de la vue
Write a reply|Écrire une réponse
Write as a patient, or try one of these.|Écrivez comme un patient ou essayez un de ces messages.
Write in English or French|Écrivez en anglais ou en français
Write the first one from a template.|Rédigez la première à partir d’un modèle.
Write the reply|Rédiger la réponse
Written by {x}|Rédigé par {x}
Wrong password, attempt 2|Mot de passe incorrect, tentative 2
Yearly pressure check for patients aged 40 and over.|Contrôle annuel de la tension oculaire à partir de 40 ans.
Yes|Oui
You are now answering this patient|Vous répondez maintenant à ce patient
You are offline. Changes are not saved until the connection returns.|Vous êtes hors ligne. Les modifications ne sont pas enregistrées avant le retour de la connexion.
You are offline. Nothing was saved.|Vous êtes hors ligne. Rien n’a été enregistré.
You are up to date|Vous êtes à jour
You cannot edit it while it is being checked.|Vous ne pouvez pas la modifier pendant sa vérification.
You cannot open this page|Vous ne pouvez pas ouvrir cette page
You enter a 6-digit code each time you sign in.|Vous saisissez un code à 6 chiffres à chaque connexion.
You need an authenticator app, such as Google Authenticator or Microsoft Authenticator.|Il vous faut une application comme Google Authenticator ou Microsoft Authenticator.
You took over from the AI assistant.|Vous avez pris le relais de l’assistant IA.
You were mentioned in a note|Vous êtes mentionné dans une note
You wrote this document, so another person must approve it.|Vous avez rédigé ce document : une autre personne doit l’approuver.
Your account|Votre compte
Your availability|Votre disponibilité
Your details|Vos informations
Your question|Votre question
Your role can read conversations but not reply.|Votre rôle permet de lire les conversations, mais pas de répondre.
Your role can read this but not change it.|Votre rôle permet de lire ceci, mais pas de le modifier.
1 reminder simulated|1 rappel simulé
at {x}|à {x}
conversations
delivered|remis
down on the previous period|en baisse par rapport à la période précédente
estimate|estimation
from {x}|à partir du {x}
in total|au total
of {n} staff|sur {n} personnes
read|lu
sent|envoyé
unread|non lues
up on the previous period|en hausse par rapport à la période précédente
waiting|en attente
with you|avec vous
{a} of {b}|{a} sur {b}
{a} of {b} conversations|{a} conversations sur {b}
{a} of {b} patients|{a} patients sur {b}
{a} of {b} points|{a} points sur {b}
{a} of {b} ratings|{a} notes sur {b}
{a} to {b}|{a} à {b}
{n} active now|{n} actives maintenant
{n} available|{n} disponibles
{n} booked by AI assistant|{n} réservés par l’assistant IA
{n} conversations
{n} conversations in the last 30 days.|{n} conversations au cours des 30 derniers jours.
{n} conversations reached staff. The first reason is a request for a person.|{n} conversations sont arrivées au personnel. Première raison : la demande de parler à une personne.
{n} days|{n} jours
{n} escalated, {p}% of all conversations|{n} escaladées, {p} % des conversations
{n} of {m} free|{n} sur {m} libres
{n} out of 5|{n} sur 5
{n} part needs attention. The rest that is connected is working.|{n} élément est à surveiller. Les autres éléments connectés fonctionnent.
{n} parts are not connected in this demo.|{n} éléments ne sont pas connectés dans cette démo.
{n} patients
{n} places free this week. Times are in Cameroon local time.|{n} places libres cette semaine. Heures locales du Cameroun.
{n} records|{n} entrées
{p} negative|{p} négatif
{p} of all conversations|{p} des conversations
{p} used|{p} utilisé
This page stopped working|Cette page ne fonctionne plus
Reload the page. If it happens again, tell your administrator.|Rechargez la page. Si cela se reproduit, prévenez votre administrateur.
Reload|Recharger
In a call|En appel
Expand menu|Agrandir le menu
Test mode|Mode test
Connecting|Connexion
Demonstration account|Compte de démonstration
Your session expired. Sign in to continue.|Votre session a expiré. Connectez-vous pour continuer.
Total {n}. Highest: {d}, {m}.|Total {n}. Maximum : {d}, {m}.
Staff member|Membre du personnel
Your role cannot see this|Votre rôle ne permet pas de voir ceci
Filter these rows|Filtrer ces lignes
No rows match this filter.|Aucune ligne ne correspond à ce filtre.
Page {a}
Choose one from the list.|Choisissez un élément de la liste.
Choose one.|Faites un choix.
Matches|Correspondances
Activate this account?|Activer ce compte ?
This person can sign in again.|Cette personne pourra se reconnecter.
View|Affichage
Account locked|Compte bloqué
Turned on two-step sign-in|A activé la connexion en deux étapes
Turned off two-step sign-in|A désactivé la connexion en deux étapes
Wrong sign-in code|Code de connexion incorrect
Gave a conversation back|A rendu une conversation
Resolved a conversation|A résolu une conversation
Booked an appointment|A réservé un rendez-vous
Cancelled an appointment|A annulé un rendez-vous
Added appointment times|A ajouté des horaires de rendez-vous
Proposed a price|A proposé un tarif
Retired a price|A retiré un tarif
Added a service|A ajouté un service
Created a ticket|A créé un ticket
Changed a ticket|A modifié un ticket
Added a referral|A ajouté une orientation
Changed a referral|A modifié une orientation
Moved a referral|A fait avancer une orientation
Added a document|A ajouté un document
Edited a document|A modifié un document
Changed a document status|A modifié le statut d’un document
Created a user|A créé un utilisateur
Changed a user|A modifié un utilisateur
Created a role|A créé un rôle
Verified a backup|A vérifié une sauvegarde
Changed a setting|A modifié un paramètre
Downloaded a report|A téléchargé un rapport
Changed an AI agent|A modifié un agent IA
Turned AI replies on or off|A activé ou désactivé les réponses de l’IA
Added an AI provider|A ajouté un fournisseur d’IA
Changed an AI provider|A modifié un fournisseur d’IA
Tested an AI provider|A testé un fournisseur d’IA
Changed the default AI provider|A changé le fournisseur d’IA par défaut
Sent reminders|A envoyé des rappels
Changed automatic messages|A modifié les messages automatiques
Added an outreach event|A ajouté une action de sensibilisation
Changed an outreach event|A modifié une action de sensibilisation
Registered a participant|A inscrit un participant
Changed a participant|A modifié un participant
Created a campaign|A créé une campagne
Changed a campaign|A modifié une campagne
Submitted a campaign|A soumis une campagne
Approved a campaign|A approuvé une campagne
Scheduled a campaign|A programmé une campagne
Cancelled a campaign|A annulé une campagne
Created a newsletter|A créé une newsletter
Changed a newsletter|A modifié une newsletter
Submitted a newsletter|A soumis une newsletter
Approved a newsletter|A approuvé une newsletter
Scheduled a newsletter|A programmé une newsletter
Deleted a newsletter|A supprimé une newsletter
Created a broadcast|A créé une diffusion
Changed a broadcast|A modifié une diffusion
Approved a broadcast|A approuvé une diffusion
Scheduled a broadcast|A programmé une diffusion
Cancelled a broadcast|A annulé une diffusion
Asked for new WhatsApp templates|A demandé les nouveaux modèles WhatsApp
Created a workflow|A créé un processus
Published a workflow|A publié un processus
Simulated a workflow run|A simulé l’exécution d’un processus
Analysed conversations|A analysé des conversations
Corrected a sentiment|A corrigé un sentiment
Scored a conversation|A évalué une conversation
Changed the price assumptions|A modifié les hypothèses de prix
Newest first. Records cannot be changed or deleted here.|Les plus récentes d’abord. Elles ne peuvent être ni modifiées ni supprimées ici.
Action code, for example auth.login|Code de l’action, par exemple auth.login
Choose another action.|Choisissez une autre action.
AI|IA
Not working|En panne
Turned off|Désactivé
Not built yet|Pas encore réalisé
Demo model. No real AI is used.|Modèle de démonstration. Aucune IA réelle n’est utilisée.
Not set up. Messages are simulated.|Non configuré. Les messages sont simulés.
Runs together with the server.|Fonctionne avec le serveur.
Must run as a separate program on the server.|Doit fonctionner comme un programme séparé sur le serveur.
Only the call simulator works.|Seul le simulateur d’appels fonctionne.
The encryption key is set.|La clé de chiffrement est définie.
BACKUP_KEY is not set, so backups cannot be created.|BACKUP_KEY n’est pas définie : aucune sauvegarde ne peut être créée.
This part has not been built.|Cette partie n’a pas été réalisée.
Messages are really sent.|Les messages sont réellement envoyés.
Access is set up, but sending is turned off.|L’accès est configuré, mais l’envoi est désactivé.
Set up, but not tested.|Configuré, mais pas testé.
{n} part needs attention.|{n} élément demande votre attention.
{n} parts need attention.|{n} éléments demandent votre attention.
{n} parts are simulated or not built yet.|{n} éléments sont simulés ou pas encore réalisés.
Problems first. Checked every 15 seconds, last at {x}.|Les problèmes d’abord. Vérifié toutes les 15 secondes, dernière fois à {x}.
Open live connections|Connexions en direct
AI provider (Mock (demonstration))|Fournisseur d’IA (démonstration)
Email (SMTP reports)|E-mail (rapports SMTP)
Redis
Object storage|Stockage de fichiers
Your changes will be lost.|Vos modifications seront perdues.
Leave|Quitter
Emergency patterns|Expressions d’urgence
One regular expression on each line, in lower case, without accents. Leave empty to use the standard ones. Your own list replaces them.|Une expression régulière par ligne, en minuscules et sans accents. Laissez vide pour utiliser les expressions standard. Votre liste les remplace.
Really sent|Réellement envoyés
Reads hospital information|Consulte les informations de l’hôpital
No earlier versions|Aucune version précédente
A version is kept each time the instructions change.|Une version est conservée à chaque modification des instructions.
Agent saved|Agent enregistré
Requests for an inactive agent go to the general assistant.|Les demandes destinées à un agent inactif vont à l’assistant général.
Version {n}. A new version is kept when the instructions change.|Version {n}. Une nouvelle version est conservée quand les instructions changent.
Choose the agent|Choisir l’agent
Check the reply|Vérifier la réponse
Check identity|Vérifier l’identité
There is no automatic reply. AI replies are off, or staff have taken over.|Il n’y a pas de réponse automatique. Les réponses de l’IA sont désactivées, ou le personnel a pris le relais.
The AI assistant is writing.|L’assistant IA écrit.
Passed to staff: {x}.|Transmis au personnel : {x}.
Passed to staff: {x}|Transmis au personnel : {x}
Safety flags|Alertes de sécurité
Key found|Clé trouvée
Key missing|Clé absente
Server account|Compte du serveur
Bedrock or Vertex AI|Bedrock ou Vertex AI
Azure, Ollama or a compatible server|Azure, Ollama ou un serveur compatible
Uses tools|Utilise des outils
Searches documents|Cherche dans les documents
Sends replies in parts|Envoie les réponses par morceaux
AI replies are off|Les réponses de l’IA sont désactivées
Save changes|Enregistrer les modifications
No real AI provider has been used yet. After adding one, run a test before making it the default.|Aucun fournisseur d’IA réel n’a encore été utilisé. Après en avoir ajouté un, testez-le avant de le choisir par défaut.
No escalations|Aucune transmission au personnel
No conversation was escalated in this period.|Aucune conversation n’a été transmise au personnel sur cette période.
Last 24 hours|Dernières 24 heures
Not known|Inconnu
No staff reply yet|Pas encore de réponse du personnel
Conversations the AI assistant answered, with no escalation and no reply from staff. The percentage is of all conversations the AI assistant answered.|Conversations auxquelles l’assistant IA a répondu, sans transmission ni réponse du personnel. Le pourcentage porte sur toutes les conversations auxquelles l’assistant IA a répondu.
Records created in this period on every channel, with their status now.|Éléments créés sur cette période, tous canaux confondus, avec leur statut actuel.
Token use multiplied by the prices entered for each provider, on every channel.|Jetons utilisés multipliés par les prix saisis pour chaque fournisseur, tous canaux confondus.
Compared with the period before.|Par rapport à la période précédente.
Updated at {x}.|Mis à jour à {x}.
Includes demonstration data.|Comprend des données de démonstration.
Longest wait {x}|Attente la plus longue : {x}
From this period|De cette période
Under 1 s|Moins de 1 s
{a} of {b} the AI answered|{a} sur {b} traitées par l’IA
{n} escalated, {p} of all conversations|{n} transmises, {p} des conversations
Status now|Statut actuel
At this rate, the month ends near {x}.|À ce rythme, le mois se terminera à environ {x}.
Spending passed the budget.|Les dépenses ont dépassé le budget.
In FCFA, by date in UTC|En FCFA, par date UTC
No cost in this period|Aucun coût sur cette période
The model in use has no price, so its cost is zero.|Le modèle utilisé n’a pas de prix, donc son coût est nul.
Costs appear after the first AI reply.|Les coûts apparaissent après la première réponse de l’IA.
Based on prices marked as checked.|Selon des prix marqués comme vérifiés.
An estimate based on example prices, not on provider tariffs.|Estimation fondée sur des prix d’exemple, et non sur les tarifs des fournisseurs.
{n} conversations analysed|{n} conversations analysées
No conversations analysed yet|Aucune conversation analysée
Use Analyse new conversations to start.|Utilisez « Analyser les nouvelles conversations » pour commencer.
An administrator can start the analysis.|Un administrateur peut lancer l’analyse.
Results come from fixed rules, not from an AI model. Read the conversation before you act.|Les résultats viennent de règles fixes, pas d’un modèle d’IA. Lisez la conversation avant d’agir.
Given by the rules|Donné par les règles
Patient rating|Note du patient
{n} responses, all time|{n} réponses depuis le début
Analysed|Analysée
What is the status of conversations?|Quel est le statut des conversations ?
What do patients ask about?|Que demandent les patients ?
No conversations in the last 30 days.|Aucune conversation ces 30 derniers jours.
{n} conversations in the last 30 days. {a} are active now, and {b} started today.|{n} conversations ces 30 derniers jours. {a} sont actives et {b} ont commencé aujourd’hui.
{x} is used most, with {p} of conversations.|{x} est le canal le plus utilisé, avec {p} des conversations.
{n} conversations reached staff. The first reason is: {x}.|{n} conversations ont été transmises au personnel. Première raison : {x}.
No conversation was escalated in the last 30 days.|Aucune conversation n’a été transmise au personnel ces 30 derniers jours.
The AI assistant handled {a} of {b} conversations alone. Staff resolved {c}.|L’assistant IA a traité seul {a} conversations sur {b}. Le personnel en a résolu {c}.
{a} conversations are active and {b} wait for staff.|{a} conversations sont actives et {b} attendent le personnel.
Patients ask most about: {x}.|Les patients demandent surtout : {x}.
No patient has answered a survey yet.|Aucun patient n’a encore répondu à une enquête.
The ratings did not load.|Les notes n’ont pas pu être chargées.
{n} stars|{n} étoiles
1 star|1 étoile
The costs did not load.|Les coûts n’ont pas pu être chargés.
Budget used this month|Budget utilisé ce mois-ci
Of referrals completed or lost|Des orientations terminées ou perdues
Search the patients who have already contacted the hospital.|Cherchez parmi les patients qui ont déjà contacté l’hôpital.
Search by the name or phone number of the patient.|Cherchez avec le nom ou le numéro du patient.
The staff who took part in this conversation.|Le personnel qui a participé à cette conversation.
The figures cover the last 90 days. The list shows every evaluation.|Les chiffres portent sur les 90 derniers jours. La liste montre toutes les évaluations.
Staff evaluated|Personnel évalué
Lowest area|Point le plus faible
Evaluations appear here.|Les évaluations apparaissent ici.
Scores|Notes
Scored by {x}, {d}|Évalué par {x}, {d}
No staff account is linked to a department.|Aucun compte du personnel n’est lié à un service.
Each person sets their own status in the top bar. Shifts and working hours are not recorded yet.|Chaque personne choisit son statut dans la barre du haut. Les horaires de travail ne sont pas encore enregistrés.
Run history|Historique des exécutions
No runs yet|Aucune exécution
Each run appears here.|Chaque exécution apparaît ici.
Run recorded. No step was carried out.|Exécution enregistrée. Aucune étape n’a été réalisée.
Simulated. No step was carried out.|Simulé. Aucune étape n’a été réalisée.
Create one to describe a repeated task.|Créez-en un pour décrire une tâche répétée.
Archive this workflow?|Archiver ce processus ?
An archived workflow cannot be published again.|Un processus archivé ne peut plus être publié.
Working hours only, {a} to {b}|Heures de travail uniquement, de {a} à {b}
Simulated for now.|Simulé pour l’instant.
The connection is not built yet.|La connexion n’est pas encore réalisée.
Everything is connected|Tout est connecté
There is nothing left to set up.|Il ne reste rien à configurer.
Nothing is connected|Rien n’est connecté
Open System Health for details.|Ouvrez État du système pour les détails.
No member of staff answered this conversation, so there is nobody to score.|Aucun membre du personnel n’a répondu à cette conversation : il n’y a personne à évaluer.
Workflows can be recorded and published, but the steps are not carried out yet. Every run is simulated.|Les processus peuvent être enregistrés et publiés, mais les étapes ne sont pas encore réalisées. Chaque exécution est simulée.
Simulate a run|Simuler une exécution
Your role can open this page but cannot read the state of the system. Ask an administrator for the permission to view system health.|Votre rôle peut ouvrir cette page mais pas lire l’état du système. Demandez à un administrateur le droit de voir l’état du système.
No transcript|Aucune transcription
Nothing was said in this call.|Rien n’a été dit pendant cet appel.
Schedule|Programmer
Date and time|Date et heure
In the time zone of this computer.|Dans le fuseau horaire de cet ordinateur.
Campaign saved|Campagne enregistrée
No campaigns with this status|Aucune campagne avec ce statut
Schedule campaign|Programmer la campagne
Edit campaign|Modifier la campagne
Plain text. Used by every email program.|Texte simple. Utilisé par tous les logiciels de messagerie.
HTML version|Version HTML
Optional. Used by email programs that show pictures and layout.|Facultatif. Utilisé par les logiciels qui affichent les images et la mise en page.
Add HTML version|Ajouter une version HTML
Save your changes first|Enregistrez d’abord vos modifications
Delete this newsletter?|Supprimer cette newsletter ?
The draft is removed for good.|Le brouillon est supprimé définitivement.
No subject yet|Pas encore d’objet
Nothing written yet|Rien n’est encore écrit
Newsletter content|Contenu de la newsletter
Newsletter deleted|Newsletter supprimée
Newsletter created|Newsletter créée
Write the first one.|Rédigez la première.
Schedule newsletter|Programmer la newsletter
The templates were not updated|Les modèles n’ont pas été mis à jour
Broadcast scheduled|Diffusion programmée
Templates appear here after they are copied from WhatsApp.|Les modèles apparaissent ici une fois copiés depuis WhatsApp.
Schedule broadcast|Programmer la diffusion
Website chat is on|Le chat du site est activé
Website chat is off|Le chat du site est désactivé
Open a test page|Ouvrir une page de test
How it looks|Aperçu
An example, not a real conversation|Un exemple, pas une vraie conversation
{a} reminders sent, {b} skipped|{a} rappels envoyés, {b} ignorés
{a} reminders simulated, {b} skipped|{a} rappels simulés, {b} ignorés
Reminders are checked every minute.|Les rappels sont vérifiés chaque minute.
Reminders are checked by a separate program on the server.|Les rappels sont vérifiés par un programme séparé sur le serveur.
WhatsApp messages are really sent.|Les messages WhatsApp sont réellement envoyés.
WhatsApp is not connected, so messages are simulated.|WhatsApp n’est pas connecté : les messages sont simulés.
Patients will receive real WhatsApp messages.|Les patients recevront de vrais messages WhatsApp.
The latest 100.|Les 100 derniers.
Up to five values from 1 to 168, separated by commas. Example: 24, 2|Jusqu’à cinq valeurs de 1 à 168, séparées par des virgules. Exemple : 24, 2
Needed when the patient has not written in the last 24 hours. Without it, those reminders are skipped.|Nécessaire si le patient n’a pas écrit depuis 24 heures. Sans modèle, ces rappels sont ignorés.
Week {a}, {b}|Semaine {a}, {b}
{x} downloaded|{x} téléchargé
The latest 31 rows of the report below.|Les 31 dernières lignes du rapport ci-dessous.
Includes demonstration data. The files contain the same columns.|Comprend des données de démonstration. Les fichiers contiennent les mêmes colonnes.
The files contain the same columns.|Les fichiers contiennent les mêmes colonnes.
The file did not pass the check|Le fichier n’a pas passé la vérification
No file has been verified|Aucun fichier n’a été vérifié
Choose to enter a setup key, then a time-based code.|Choisissez de saisir une clé de configuration, puis un code basé sur l’heure.
Sending is not available yet, so nothing leaves at this time.|L’envoi n’est pas encore disponible : rien ne partira à ce moment.
Email delivery is not available yet. Newsletters can be written and approved but not sent.|L’envoi d’e-mails n’est pas encore disponible. Les newsletters peuvent être rédigées et approuvées, mais pas envoyées.
WhatsApp is not connected. Broadcasts can be prepared, but they reach nobody.|WhatsApp n’est pas connecté. Les diffusions peuvent être préparées, mais elles n’atteignent personne.
Backups cannot be created, because BACKUP_KEY is not set. Set it on the server, restart the server, and keep a copy of the key in another place.|Les sauvegardes sont impossibles, car BACKUP_KEY n’est pas définie. Définissez-la sur le serveur, redémarrez-le et gardez une copie de la clé ailleurs.
Search saved replies|Chercher dans les réponses enregistrées
There are no saved replies yet.|Il n’y a pas encore de réponse enregistrée.
Example AI model|Modèle d’IA d’exemple
Automatic message|Message automatique
Not sent.|Non envoyé.
Returned to the AI assistant|Rendue à l’assistant IA
Letters without accents, numbers, spaces and hyphens. Example: insurance|Lettres sans accents, chiffres, espaces et tirets. Exemple : assurance
Appointment {x} booked|Rendez-vous {x} réservé
A demo patient cannot take a real appointment time.|Un patient de démonstration ne peut pas prendre un vrai horaire de rendez-vous.
This patient needs a name and a phone number first. Use the Appointments page.|Ce patient doit d’abord avoir un nom et un numéro. Utilisez la page Rendez-vous.
No free times in the next 14 days.|Aucun horaire libre dans les 14 prochains jours.
Last message|Dernier message
Patient tags|Étiquettes du patient
The history did not load.|L’historique n’a pas pu être chargé.
No earlier activity.|Aucune activité précédente.
Nothing matches|Aucun résultat
Change the filters or search for another name.|Modifiez les filtres ou cherchez un autre nom.
Conversations you take over appear here.|Les conversations que vous prenez en charge apparaissent ici.
Hospital number|Numéro d’hôpital
Search for another name or phone number.|Cherchez un autre nom ou numéro.
Demo patient|Patient de démonstration
Only the latest 500 messages are shown.|Seuls les 500 derniers messages sont affichés.
Clear filters|Effacer les filtres
Refused consent|Consentement refusé
Choose a file that is not empty and is at most 15 MB.|Choisissez un fichier non vide de 15 Mo au maximum.
This type of file cannot be read.|Ce type de fichier ne peut pas être lu.
Leave empty to use the name of the file.|Laissez vide pour utiliser le nom du fichier.
Valid until|Valable jusqu’au
Example: What should I bring to my consultation?|Exemple : que dois-je apporter à ma consultation ?
{n} published passages searched|{n} passages publiés consultés
Match {n}|Correspondance {n}
Words found {a}, similar meaning {b}|Mots trouvés {a}, sens proche {b}
The AI assistant answers only when the best match reaches the lowest confidence in Settings.|L’assistant IA ne répond que si la meilleure correspondance atteint la confiance minimale des Paramètres.
This is an example text. MICEI must check it before real use.|Ceci est un texte d’exemple. MICEI doit le vérifier avant une utilisation réelle.
example|exemple
All categories|Toutes les catégories
Hospital overview|Présentation de l’hôpital
Hospital locations and directions|Adresses et accès
Consultation services|Services de consultation
Ophthalmological specialties|Spécialités ophtalmologiques
Consultation categories|Catégories de consultation
Approved prices|Tarifs approuvés
Insurance information|Informations sur l’assurance
Appointment procedures|Prise de rendez-vous
Cataract surgery information|Informations sur la chirurgie de la cataracte
Retina services|Services de rétine
Glaucoma services|Services du glaucome
Paediatric ophthalmology|Ophtalmologie pédiatrique
Diagnostic investigations|Examens de diagnostic
Optical shop|Boutique d’optique
Outreach programmes|Programmes de sensibilisation
Approved patient preparation instructions|Consignes de préparation approuvées
Patient policies|Règles pour les patients
Frequently asked questions|Questions fréquentes
Only the first 500 times are shown. Choose a department to see the rest.|Seuls les 500 premiers horaires sont affichés. Choisissez un service pour voir la suite.
From day|À partir du
No appointment matches this day and status.|Aucun rendez-vous ne correspond à ce jour et à ce statut.
Booked appointments appear here.|Les rendez-vous réservés apparaissent ici.
Free times in the next 31 days.|Horaires libres dans les 31 prochains jours.
{n} times added|{n} horaires ajoutés
These times already exist|Ces horaires existent déjà
The price must be approved before the AI assistant can use it.|Le tarif doit être approuvé avant que l’assistant IA puisse l’utiliser.
Latest ratings|Dernières notes
The survey asks for a number from 1 to 5. It does not collect comments.|L’enquête demande un chiffre de 1 à 5. Elle ne recueille pas de commentaires.
Participant updated|Participant mis à jour
{n} registered|{n} inscrits
{n} places
No participants yet|Aucun participant
Registered patients appear here.|Les patients inscrits apparaissent ici.
Remove referral|Retirer l’orientation
Mark as referred|Marquer comme orienté
The latest 200 are shown.|Les 200 derniers sont affichés.
Event saved|Action enregistrée
No events with this status|Aucune action avec ce statut
Planned events appear here.|Les actions prévues apparaissent ici.
Edit event|Modifier l’action
0 means no limit.|0 signifie aucune limite.
Ticket saved. The patient was told.|Ticket enregistré. Le patient a été prévenu.
Status: {x}|Statut : {x}
Priority: {x}|Priorité : {x}
Assigned|Attribué à
No tickets with this status|Aucun ticket avec ce statut
The latest 200 tickets are shown.|Les 200 derniers tickets sont affichés.
This ticket was not found|Ce ticket est introuvable
No ticket selected|Aucun ticket sélectionné
Do not write clinical details here.|N’écrivez pas de détails cliniques ici.
Some prices are examples, not official MICEI prices.|Certains tarifs sont des exemples, pas des tarifs officiels de MICEI.
Referred to the hospital|Orienté vers l’hôpital
Knowledge|Connaissances
Thanks|Remerciements
Medical emergency|Urgence médicale
Awaiting patient|En attente du patient
VIP
Fast Track/Express|Accès rapide/Express
The server had a problem. Check the list before you try again, because your change may have been saved.|Le serveur a rencontré un problème. Vérifiez la liste avant de réessayer, car votre modification a peut-être été enregistrée.
The server had a problem. Try again in a moment.|Le serveur a rencontré un problème. Réessayez dans un instant.
You do not have permission to perform this action|Vous n’avez pas le droit d’effectuer cette action
Saving assumptions requires settings or pricing approval permission|Enregistrer ces hypothèses demande le droit de gérer les paramètres ou d’approuver les tarifs
A provider with this name already exists|Un fournisseur porte déjà ce nom
A reason is required to disable AI responses|Une raison est nécessaire pour désactiver les réponses de l’IA
Too many login attempts. Please try again later.|Trop de tentatives de connexion. Réessayez plus tard.
Invalid email or password|E-mail ou mot de passe incorrect
Account temporarily locked after repeated failed sign-ins. Try again later.|Compte bloqué temporairement après plusieurs échecs. Réessayez plus tard.
Invalid authentication code|Code incorrect
Multi-factor authentication is already enabled|La connexion en deux étapes est déjà activée
That code is not valid. Check the time on your phone and try again.|Ce code n’est pas valable. Vérifiez l’heure de votre téléphone et réessayez.
Password is incorrect|Mot de passe incorrect
A user with this email already exists|Un utilisateur a déjà cet e-mail
Only a Super Administrator can create another Super Administrator|Seul un super administrateur peut en créer un autre
Only a Super Administrator can modify a Super Administrator|Seul un super administrateur peut en modifier un autre
Only a Super Administrator can grant the Super Administrator role|Seul un super administrateur peut donner ce rôle
You cannot deactivate your own account|Vous ne pouvez pas désactiver votre propre compte
Schedule time must be in the future|L’heure doit être dans le futur
End date must be after start date|La date de fin doit suivre la date de début
Cancelled events cannot be modified|Une action annulée ne peut pas être modifiée
Cannot register participants for a cancelled event|Impossible d’inscrire un participant à une action annulée
Cannot register participants for a completed event|Impossible d’inscrire un participant à une action terminée
This event has reached its maximum number of participants|Cette action est complète
This contact is already registered for this event|Ce patient est déjà inscrit à cette action
Conversation not found|Conversation introuvable
Conversation is already resolved|La conversation est déjà résolue
Another agent handles this conversation|Un autre agent gère cette conversation
Take over the conversation before releasing it|Prenez en charge la conversation avant de la rendre
Enter a message|Saisissez un message
The simulator is disabled in production mode|Le simulateur est désactivé en production
The call simulator is disabled in production mode|Le simulateur d’appels est désactivé en production
Reminder offsets must be between 1 and 168 hours|Les délais doivent être entre 1 et 168 heures
Four-eyes rule: a document cannot be approved by its author|Règle des quatre yeux : l’auteur d’un document ne peut pas l’approuver
An amount is required unless the price is set after individual assessment|Un montant est nécessaire, sauf si le tarif est fixé après un examen
Only draft prices can be approved|Seuls les tarifs en brouillon peuvent être approuvés
Document the resolution before resolving or closing a ticket|Décrivez la solution avant de résoudre ou de clore un ticket
No fields to update|Aucune modification
Open escalations|Transmissions en cours
{n} in total|{n} au total
Human|Demande d’une personne
Patient requested human|Le patient demande une personne
Awaiting human|En attente du personnel
Handled by AI|Traité par l’IA
Verify again|Vérifier de nouveau
Failed integration|Connexion en panne
Tool not authorised|Action non autorisée
Suspected abuse|Abus possible
Repeated misunderstanding|Incompréhension répétée
Clinical question|Question médicale
Insufficient knowledge|Information manquante
Identity verification unavailable|Vérification d’identité indisponible
Identity verification failed|Échec de la vérification d’identité
AI disabled|IA désactivée
AI error|Erreur de l’IA
Transferred to human|Transmis au personnel
Clinical|Question médicale
Blocked|Bloqué
Greeting|Salutation
Appointment view|Voir un rendez-vous
Appointment reschedule|Déplacer un rendez-vous
Appointment cancel|Annuler un rendez-vous
Appointment book|Prendre un rendez-vous
Abandoned|Abandonné
KB|Ko
A different person must review it.|Une autre personne doit la vérifier.
A manager must approve it.|Un responsable doit l’approuver.
Approve this evaluation?|Approuver cette évaluation ?
Approved by {x}, {d}|Approuvée par {x}, {d}
Approved evaluations of your own work. You cannot change them.|Évaluations approuvées de votre propre travail. Vous ne pouvez pas les modifier.
Choose another status.|Choisissez un autre statut.
Delete this evaluation?|Supprimer cette évaluation ?
Edit evaluation|Modifier l’évaluation
Evaluation approved|Évaluation approuvée
Evaluation deleted|Évaluation supprimée
Evaluation saved|Évaluation enregistrée
Final. The person evaluated can read it.|Définitive. La personne évaluée peut la lire.
It becomes final and the person evaluated can read it.|Elle devient définitive et la personne évaluée peut la lire.
Keep as a draft|Garder en brouillon
Mark as reviewed|Marquer comme vérifiée
Marked as reviewed|Marquée comme vérifiée
Only visible to quality staff. Submit it when every area is scored.|Visible seulement par le personnel qualité. Soumettez-la quand chaque critère est noté.
Only you answered this conversation. You cannot evaluate yourself.|Personne d’autre que vous n’a répondu à cette conversation. Vous ne pouvez pas vous évaluer.
Return|Renvoyer
Return to the writer|Renvoyer à l’auteur
Returned to the writer|Renvoyée à l’auteur
Reviewed by {x}, {d}|Vérifiée par {x}, {d}
Score every area first|Notez d’abord chaque critère
The deletion is recorded in the audit log.|La suppression est inscrite au journal d’audit.
The evaluation becomes a draft again and the writer is told why.|L’évaluation redevient un brouillon et son auteur en est informé avec le motif.
The figures cover the last 90 days and leave out drafts. The list shows every evaluation.|Les chiffres couvrent les 90 derniers jours, sans les brouillons. La liste montre toutes les évaluations.
You can finish it and submit it later.|Vous pourrez la terminer et la soumettre plus tard.
You will see your evaluations here once they are approved.|Vos évaluations apparaîtront ici une fois approuvées.
A policy for one department wins over a general one.|Une règle propre à un service l’emporte sur une règle générale.
An administrator can set how fast staff should answer.|Un administrateur peut fixer le délai de réponse du personnel.
Average first reply|Première réponse moyenne
Average resolution|Résolution moyenne
By priority|Par priorité
Choose at least one working day|Choisissez au moins un jour ouvré
Conversations in this period are still waiting.|Les conversations de cette période attendent encore.
Counted time|Temps compté
Every conversation that started in this period, measured against the targets that are active now.|Toutes les conversations commencées dans cette période, comparées aux objectifs actifs aujourd’hui.
First replies by day|Premières réponses par jour
First replies on time|Premières réponses à temps
First replies on time by channel|Premières réponses à temps par canal
If the AI assistant keeps a conversation, its own answer counts as the first reply. If staff receive it, only a staff reply counts. Public holidays are counted as working days.|Si l’assistant IA garde la conversation, sa réponse compte comme première réponse. Si le personnel la reçoit, seule une réponse du personnel compte. Les jours fériés sont comptés comme des jours ouvrés.
Late|En retard
Late conversations appear here.|Les conversations en retard apparaissent ici.
Late now|En retard maintenant
Monday|Lundi
Tuesday|Mardi
Wednesday|Mercredi
Thursday|Jeudi
Friday|Vendredi
Saturday|Samedi
Sunday|Dimanche
every day|tous les jours
No conversation in this period matches an active reply target.|Aucune conversation de cette période ne correspond à un objectif actif.
No one is waiting too long|Personne n’attend trop longtemps
No replies yet|Aucune réponse pour l’instant
Nothing to measure|Rien à mesurer
On time|À temps
On time and late|À temps et en retard
Reply targets|Délais de réponse
Resolved on time|Résolues à temps
Staff are warned when 80% of the time has passed. Supervisors are told when a reply is late.|Le personnel est averti quand 80 % du délai est écoulé. Les superviseurs sont informés en cas de retard.
Still waiting for staff|Attendent encore le personnel
Target|Objectif
Targets|Objectifs
Unknown patient|Patient inconnu
With|Avec
Working days|Jours ouvrés
Working hours start|Début des heures de travail
Working hours end|Fin des heures de travail
Working hours must end after they start|Les heures de travail doivent finir après leur début
Your role can see how many conversations are late, but not which patients.|Votre rôle voit le nombre de conversations en retard, mais pas les patients concernés.
{a} of {b} replies|{a} réponses sur {b}
{a} of {b} cases held by staff|{a} cas suivis par le personnel sur {b}
replies|réponses
Everything is set, but it is not in use yet.|Tout est configuré, mais ce n’est pas encore utilisé.
Messages from the website|Messages du site web
Not in use|Non utilisé
Ready|Prêt
Set|Configuré
Simulated for now. Nothing leaves this system.|Simulé pour le moment. Rien ne sort de ce système.
Due {d}|Échéance {d}
Reply due in {x}|Répondre dans {x}
Reply late by {x}|Réponse en retard de {x}
Resolution late by {x}|Résolution en retard de {x}
Resolve in {x}|Résoudre dans {x}
Quality|Qualité
Reply target|Délai de réponse
A reply is due soon|Une réponse est bientôt attendue
A reply is late|Une réponse est en retard
A conversation must be resolved soon|Une conversation doit bientôt être résolue
A conversation is past its resolution target|Une conversation a dépassé son délai de résolution
A patient needs urgent help|Un patient a besoin d’une aide urgente
A patient needs staff|Un patient a besoin du personnel
An evaluation was returned to you|Une évaluation vous a été renvoyée
You have a new quality evaluation|Vous avez une nouvelle évaluation qualité
A real provider, chosen in Providers|Un vrai fournisseur, choisi dans Fournisseurs
Test with real questions in English and French before patients use it.|Testez avec de vraies questions en anglais et en français avant l’usage par les patients.
A public HTTPS address for the webhook.|Une adresse HTTPS publique pour le webhook.
Copying templates from Meta is not built yet.|La copie des modèles depuis Meta n’est pas encore construite.
Sending newsletters is not built yet.|L’envoi des lettres n’est pas encore construit.
Patient records have no email address field.|Les fiches des patients n’ont pas de champ pour l’adresse e-mail.
Check the message format in the provider's documentation.|Vérifiez le format des messages dans la documentation du fournisseur.
The Asterisk version and access to the telephone system are needed to choose the connection method.|La version d’Asterisk et l’accès au système téléphonique sont nécessaires pour choisir le mode de connexion.
Add the website's address to CORS_ORIGINS.|Ajoutez l’adresse du site web à CORS_ORIGINS.
The supplier's technical documents are needed.|Les documents techniques du fournisseur sont nécessaires.
Keep a copy of the key outside the server.|Gardez une copie de la clé hors du serveur.
Model name|Nom du modèle
Changed an evaluation|A modifié une évaluation
Submitted an evaluation|A soumis une évaluation
Reviewed an evaluation|A vérifié une évaluation
Returned an evaluation|A renvoyé une évaluation
Approved an evaluation|A approuvé une évaluation
Deleted an evaluation|A supprimé une évaluation
Downloaded the evaluations|A téléchargé les évaluations
Changed a workflow|A modifié un processus
Paused a workflow|A suspendu un processus
Archived a workflow|A archivé un processus
Added a reply target|A ajouté un délai de réponse
Changed a reply target|A modifié un délai de réponse
Deleted a reply target|A supprimé un délai de réponse
A reply target was missed|Un délai de réponse a été dépassé
Choose a conversation first|Choisissez d’abord une conversation
No staff in this conversation|Aucun personnel dans cette conversation
Not decided|Non décidé
A label for the subject. It does not fill in the content.|Une étiquette pour le sujet. Elle ne remplit pas le contenu.
It can then be scheduled.|Elle pourra ensuite être planifiée.
No approved template yet|Aucun modèle approuvé pour l’instant
The call is connected. Type what the caller says, or press a key.|L’appel est connecté. Écrivez ce que dit l’appelant, ou appuyez sur une touche.
The caller was passed to staff. This transfer is simulated.|L’appelant a été transféré au personnel. Ce transfert est simulé.
Filters|Filtres
{n} active|{n} actifs
24 h|24 h
7 days|7 jours
30 days|30 jours
90 days|90 jours
12 months|12 mois
vs period before|vs période préc.
Weekends|Week-ends
Total|Total
Difference|Écart
{n} peak|{n} (pic)
Share of conversations|Part des conversations
Other conversations|Autres conversations
Conversations fall on {n} of the {m} days shown, so each day is a column.|Les conversations tombent sur {n} des {m} jours affichés ; chaque jour est donc une colonne.
Browse {n} templates|Parcourir {n} modèles
Layout|Mise en page
Colours|Couleurs
All layouts|Toutes les mises en page
All colours|Toutes les couleurs
{n} templates|{n} modèles
Logo address|Adresse du logo
A picture on the web, starting with https://. Shown at the top of the email.|Une image sur le web, commençant par https://. Affichée en haut de l'email.
Designs|Modèles
Kind of message|Type de message
All kinds|Tous les types
{n} designs|{n} modèles
Copied. Create it in WhatsApp Manager; Meta must approve it before it can be sent.|Copié. Créez-le dans WhatsApp Manager ; Meta doit l'approuver avant l'envoi.
Could not copy. Select the text and copy it.|Copie impossible. Sélectionnez le texte et copiez-le.
These are starting points to copy. WhatsApp only delivers templates that Meta has approved, so create the copy in WhatsApp Manager, wait for approval, then update the templates here.|Ce sont des points de départ à copier. WhatsApp ne distribue que les modèles approuvés par Meta : créez la copie dans WhatsApp Manager, attendez l'approbation, puis mettez à jour les modèles ici.
Folders|Dossiers
Reading pane|Volet de lecture
Connect WhatsApp|Connecter WhatsApp
Step by step. Passwords and tokens are kept on the server, never in this screen.|Pas à pas. Les mots de passe et jetons restent sur le serveur, jamais dans cet écran.
In Meta for Developers|Dans Meta for Developers
Create an app with the WhatsApp product. Use the free TEST phone number first, and add only authorised test recipients.|Créez une application avec le produit WhatsApp. Utilisez d'abord le numéro de TEST gratuit et n'ajoutez que des destinataires de test autorisés.
Tell Meta where to send messages|Indiquez à Meta où envoyer les messages
In WhatsApp, Configuration, paste this callback address. It must be a public https address, so use your hosted address, not localhost.|Dans WhatsApp, Configuration, collez cette adresse de rappel. Elle doit être une adresse https publique : utilisez l'adresse hébergée, pas localhost.
Callback address|Adresse de rappel
Verify token|Jeton de vérification
Make a random token, paste it in Meta, and give the same value to your IT administrator.|Générez un jeton aléatoire, collez-le dans Meta et donnez la même valeur à votre administrateur informatique.
Make another|En générer un autre
Make a token|Générer un jeton
This token is shown once and is not saved by this system. Set it on the server as WHATSAPP_VERIFY_TOKEN.|Ce jeton n'est affiché qu'une fois et n'est pas enregistré par ce système. Définissez-le sur le serveur comme WHATSAPP_VERIFY_TOKEN.
Give the server its settings|Donnez ses paramètres au serveur
An IT administrator sets these in the server environment and restarts it. Copy the values from Meta; do not send them by email or chat.|Un administrateur informatique les définit dans l'environnement du serveur puis le redémarre. Copiez les valeurs depuis Meta ; ne les envoyez pas par email ou chat.
Check the connection|Vérifier la connexion
The test signs in to Meta and reads the phone number. It sends no message to any patient.|Le test se connecte à Meta et lit le numéro de téléphone. Il n'envoie aucun message à un patient.
Going live|Passage en production
Real messages to patients stay off until the hospital approves and IT switches on WHATSAPP_LIVE_ENABLED. Until then, sends are simulated and nothing reaches a phone.|Les messages réels aux patients restent désactivés tant que l'hôpital n'a pas approuvé et que l'informatique n'a pas activé WHATSAPP_LIVE_ENABLED. D'ici là, les envois sont simulés et rien n'atteint un téléphone.
Address copied|Adresse copiée
Token copied|Jeton copié
Loading…|Chargement…
Add a provider in AI Providers (a local Ollama or vLLM address needs no key).|Ajoutez un fournisseur dans Fournisseurs d'IA (une adresse Ollama ou vLLM locale n'a pas besoin de clé).
Put its key in the server environment, never in this screen.|Placez sa clé dans l'environnement du serveur, jamais dans cet écran.
Choose which AI job uses it under AI tasks.|Choisissez quelle tâche d'IA l'utilise dans Tâches d'IA.
Press Test.|Appuyez sur Tester.
Create a Meta app with the WhatsApp product and a TEST phone number.|Créez une application Meta avec le produit WhatsApp et un numéro de TEST.
Set the five WHATSAPP_ values on the server.|Définissez les cinq valeurs WHATSAPP_ sur le serveur.
Register https://<your address>/webhooks/whatsapp as the callback with the verify token.|Enregistrez https://<votre adresse>/webhooks/whatsapp comme rappel avec le jeton de vérification.
Add only authorised test recipients. Keep WHATSAPP_LIVE_ENABLED off until the hospital approves.|N'ajoutez que des destinataires de test autorisés. Laissez WHATSAPP_LIVE_ENABLED désactivé jusqu'à l'accord de l'hôpital.
Create a dedicated mailbox for the contact centre.|Créez une boîte mail dédiée au centre de contact.
Set SMTP_HOST, SMTP_PORT, SMTP_SECURITY, SMTP_USER, SMTP_PASSWORD and SMTP_FROM; add IMAP_* for incoming mail.|Définissez SMTP_HOST, SMTP_PORT, SMTP_SECURITY, SMTP_USER, SMTP_PASSWORD et SMTP_FROM ; ajoutez IMAP_* pour le courrier entrant.
Press Test: it connects and signs in but sends nothing.|Appuyez sur Tester : il se connecte et s'authentifie mais n'envoie rien.
Send a test newsletter to an isolated mailbox first.|Envoyez d'abord une newsletter de test à une boîte isolée.
Get the gateway's HTTP address and token from the provider.|Obtenez l'adresse HTTP et le jeton de la passerelle auprès du fournisseur.
Set SMS_API_URL and SMS_API_TOKEN, and the field names the gateway expects.|Définissez SMS_API_URL et SMS_API_TOKEN, ainsi que les noms de champs attendus par la passerelle.
Test with one authorised number in the provider's console.|Testez avec un seul numéro autorisé dans la console du fournisseur.
Collect the PBX details listed in docs/TELEPHONY_INTEGRATION.md.|Rassemblez les informations du PBX listées dans docs/TELEPHONY_INTEGRATION.md.
Create a restricted AMI or ARI user for this application.|Créez un utilisateur AMI ou ARI restreint pour cette application.
Nothing connects until IT approves the network path.|Rien ne se connecte tant que l'informatique n'a pas approuvé le chemin réseau.
Ask the EHR supplier for the API documents listed in docs/EHR_INTEGRATION_REQUIREMENTS.md.|Demandez au fournisseur du DME les documents d'API listés dans docs/EHR_INTEGRATION_REQUIREMENTS.md.
A read-only service account and a test environment are needed first.|Un compte de service en lecture seule et un environnement de test sont nécessaires d'abord.
Generate a key (see .env.example), keep a copy outside the server.|Générez une clé (voir .env.example) et gardez une copie hors du serveur.
Test a restore on a copy.|Testez une restauration sur une copie.
Add the website address to CORS_ORIGINS.|Ajoutez l'adresse du site web à CORS_ORIGINS.
Paste the snippet from Website chat into the page.|Collez l'extrait de Chat web dans la page.
Run python -m app.worker as its own service, with RUN_SCHEDULER=false on the API.|Exécutez python -m app.worker comme service distinct, avec RUN_SCHEDULER=false sur l'API.
Check this row shows a recent cycle.|Vérifiez que cette ligne montre un cycle récent.
SQLite is fine for a pilot. For production use PostgreSQL (docs/POSTGRESQL_MIGRATION.md).|SQLite convient pour un pilote. En production, utilisez PostgreSQL (docs/POSTGRESQL_MIGRATION.md).
Set WHATSAPP_VERIFY_TOKEN and WHATSAPP_APP_SECRET.|Définissez WHATSAPP_VERIFY_TOKEN et WHATSAPP_APP_SECRET.
The address must be public HTTPS.|L'adresse doit être en HTTPS public.
Choose a speech-to-text provider under AI tasks (a local one works).|Choisissez un fournisseur de reconnaissance vocale dans Tâches d'IA (un fournisseur local convient).
No transcript is made until a provider is set. Voice notes stay playable either way.|Aucune transcription n'est faite tant qu'un fournisseur n'est pas défini. Les messages vocaux restent écoutables dans tous les cas.
Demo tools|Outils de démonstration
Describe it with AI|Décrire avec l'IA
Describe your newsletter|Décrivez votre newsletter
Only the description below is sent to your AI provider. Do not type patient names, phone numbers or health details. The AI can make mistakes: read every line before you send.|Seule la description ci-dessous est envoyée à votre fournisseur d'IA. Ne saisissez ni noms de patients, ni numéros de téléphone, ni données de santé. L'IA peut se tromper : relisez chaque ligne avant l'envoi.
What should it say?|Que doit-elle dire ?
For example: a friendly reminder about a free glaucoma screening day for adults over 40, with two tips to protect your eyes.|Par exemple : un rappel amical pour une journée de dépistage gratuit du glaucome pour les adultes de plus de 40 ans, avec deux conseils pour protéger les yeux.
Draft by {x}.|Brouillon de {x}.
The description left this server.|La description a quitté ce serveur.
Write a draft|Rédiger un brouillon
Use this draft|Utiliser ce brouillon
Replace the current design with this draft?|Remplacer le modèle actuel par ce brouillon ?
Draft added. Check every detail and add your links.|Brouillon ajouté. Vérifiez chaque détail et ajoutez vos liens.
Newsletter drafts|Brouillons de newsletter
Hide details and actions|Masquer les détails et actions
Show details and actions|Afficher les détails et actions
Writing an internal note: only staff see it. Press to reply to the patient again.|Note interne : seul le personnel la voit. Appuyez pour répondre de nouveau au patient.
Write an internal note instead of a reply|Écrire une note interne au lieu d une réponse
Emoji|Émojis
Share or reuse text|Partager ou réutiliser du texte
Photos|Photos
Camera|Appareil photo
Smileys|Visages
Gestures|Gestes
Care|Soins
Time and places|Heures et lieux
Voice note|Message vocal
Recording…|Enregistrement…
Passages from your published documents that match the patient's last message. Choosing one only fills the box.|Passages de vos documents publiés qui correspondent au dernier message du patient. En choisir un remplit seulement la zone de texte.
Connect Groq|Connecter Groq
Free to try. Three steps.|Gratuit pour essayer. Trois étapes.
Create a free key at console.groq.com.|Créez une clé gratuite sur console.groq.com.
Put it in the server settings (Render, Environment) as GROQ_API_KEY. Never type it here or send it in a message.|Placez-la dans les paramètres du serveur (Render, Environment) sous le nom GROQ_API_KEY. Ne la saisissez jamais ici et ne l'envoyez pas dans un message.
Choose the model below and press Connect. The address and type are filled in for you.|Choisissez le modèle ci-dessous et appuyez sur Connecter. L'adresse et le type sont remplis pour vous.
Use it for|L'utiliser pour
Newsletter drafts only|Brouillons de newsletter seulement
Every AI job that can use it|Toutes les tâches d'IA qui peuvent l'utiliser
Llama 3.3 70B (better answers)|Llama 3.3 70B (meilleures réponses)
Llama 3.1 8B (faster)|Llama 3.1 8B (plus rapide)
Connected. The key was found on the server. Press Test in the list below.|Connecté. La clé a été trouvée sur le serveur. Appuyez sur Tester dans la liste ci-dessous.
Saved, but GROQ_API_KEY was not found on the server yet. Add it and restart the service.|Enregistré, mais GROQ_API_KEY n'a pas encore été trouvée sur le serveur. Ajoutez-la et redémarrez le service.
Chosen for: {x}|Choisi pour : {x}
Text sent to an outside provider leaves this server. In test or live mode the hospital's safety limits still apply, so patient chat answers stay restricted. Use synthetic data only while testing.|Le texte envoyé à un fournisseur externe quitte ce serveur. En mode test ou réel, les limites de sécurité de l'hôpital s'appliquent toujours : les réponses du chat patient restent restreintes. N'utilisez que des données synthétiques pendant les tests.
Add another provider|Ajouter un autre fournisseur
Other phone numbers and emails|Autres numéros et courriels
The phone and email above are the main ones. Messages and reminders use them. A number can belong to one patient only.|Le téléphone et le courriel ci-dessus sont les principaux. Les messages et rappels les utilisent. Un numéro ne peut appartenir qu'à un seul patient.
No other numbers or emails.|Aucun autre numéro ni courriel.
Make main|Rendre principal
Main number changed|Numéro principal changé
Label (optional)|Libellé (facultatif)
work, spouse…|travail, conjoint…
Number|Numéro
Import patients|Importer des patients
Import|Importer
Use a CSV or Excel (.xlsx) file. The first row names the columns: Name, Phone, Email, and optionally Phone 2, Email 2, Language, Tags, Patient number, Notes. French column names work too.|Utilisez un fichier CSV ou Excel (.xlsx). La première ligne nomme les colonnes : Nom, Téléphone, Courriel, et en option Téléphone 2, Courriel 2, Langue, Étiquettes, Numéro de patient, Notes. Les noms de colonnes en anglais fonctionnent aussi.
Numbers without a country code are read as Cameroon (+237).|Les numéros sans indicatif pays sont lus comme camerounais (+237).
A phone number that already exists is never saved twice. The existing patient gets the new numbers and emails.|Un numéro déjà existant n'est jamais enregistré deux fois. Le patient existant reçoit les nouveaux numéros et courriels.
Imported patients are marked “consent not recorded”. Nothing is sent to anyone.|Les patients importés sont marqués « consentement non enregistré ». Rien n'est envoyé à personne.
Choose a file|Choisir un fichier
Example file|Fichier d'exemple
Check the file|Vérifier le fichier
Preview. Nothing has been saved yet.|Aperçu. Rien n'a encore été enregistré.
Done.|Terminé.
Unchanged|Inchangés
Rows that were skipped|Lignes ignorées
Row {n}|Ligne {n}
Import {n} patients|Importer {n} patients
Name is missing|Le nom est manquant
Phone or email is not valid|Téléphone ou courriel non valide
No phone or email|Ni téléphone ni courriel
Same phone number appears twice in the file|Le même numéro apparaît deux fois dans le fichier
These numbers belong to two different patients. Merge them first|Ces numéros appartiennent à deux patients différents. Fusionnez-les d'abord
This number belongs to a demonstration record|Ce numéro appartient à une fiche de démonstration
Surveys|Questionnaires
Your own questions, answered on a link|Vos propres questions, avec réponse via un lien
New survey|Nouveau questionnaire
Edit survey|Modifier le questionnaire
Survey saved|Questionnaire enregistré
Rating from 1 to 5|Note de 1 à 5
Yes or no|Oui ou non
Choose one answer|Choisir une réponse
Free text|Texte libre
Write questions about the visit or the service. Do not ask for medical details. Answers are anonymous: no name or number is kept with them.|Écrivez des questions sur la visite ou le service. Ne demandez pas de détails médicaux. Les réponses sont anonymes : aucun nom ni numéro n'est conservé avec elles.
Title (French)|Titre (français)
Introduction|Introduction
Introduction (French)|Introduction (français)
Question {n}|Question {n}
Must be answered|Réponse obligatoire
Question (French)|Question (français)
Answer {n}|Réponse {n}
Answer {n} (French)|Réponse {n} (français)
Add an answer|Ajouter une réponse
Remove this question|Supprimer cette question
Add a question|Ajouter une question
Thank-you message|Message de remerciement
Thank-you message (French)|Message de remerciement (français)
No answers yet.|Aucune réponse pour le moment.
{n} answers|{n} réponses
{n} answered|{n} réponses à cette question
Average|Moyenne
Survey|Questionnaire
Copy link|Copier le lien
Link copied|Lien copié
Copy the link from the list|Copiez le lien depuis la liste
No surveys yet|Aucun questionnaire
Write your own questions, open the survey, then send its link to patients.|Écrivez vos propres questions, ouvrez le questionnaire, puis envoyez son lien aux patients.
Delete this survey?|Supprimer ce questionnaire ?
It has no answers.|Il n'a aucune réponse.
How to send it: open the survey, copy its link, and put the link in a campaign, a newsletter or a WhatsApp broadcast. Those already respect consent and approval, and they say “simulated” until real sending is switched on. The link works for anyone who has it, so share it only with patients.|Comment l'envoyer : ouvrez le questionnaire, copiez son lien et placez-le dans une campagne, une newsletter ou une diffusion WhatsApp. Celles-ci respectent déjà le consentement et l'approbation, et indiquent « simulé » tant que l'envoi réel n'est pas activé. Le lien fonctionne pour toute personne qui l'a : ne le partagez qu'avec des patients.
Service level, today|Niveau de service, aujourd'hui
First replies sent within their target time|Premières réponses envoyées dans le délai cible
No reply was measured today.|Aucune réponse mesurée aujourd'hui.
Average time to first reply|Délai moyen de première réponse
Today, in minutes|Aujourd'hui, en minutes
Left without a reply|Parti sans réponse
Handed to staff today and closed with no staff reply|Transmis au personnel aujourd'hui et clôturé sans réponse du personnel
Nobody was handed to staff today.|Personne n'a été transmis au personnel aujourd'hui.
{a} of {h} handovers|{a} sur {h} transmissions
Or write an email address|Ou saisissez une adresse e-mail
Use this address|Utiliser cette adresse
This address is not from the patient directory. The email is recorded in the audit log, and it is simulated until real sending is switched on.|Cette adresse ne vient pas du répertoire des patients. L'e-mail est consigné dans le journal d'audit, et il est simulé tant que l'envoi réel n'est pas activé.
Any email address, separated by commas.|N'importe quelle adresse e-mail, séparées par des virgules.
Upload your own picture|Téléversez votre propre image
JPEG, PNG or WebP, up to 4 MB. It is resized and stored on this server. Do not use pictures that show identifiable patients without their written consent.|JPEG, PNG ou WebP, jusqu'à 4 Mo. Elle est redimensionnée et conservée sur ce serveur. N'utilisez pas d'images où des patients sont identifiables sans leur consentement écrit.
Or choose a sample picture|Ou choisissez une image d'exemple
Sample pictures|Images d'exemple
The samples are drawings, not photographs. Replace them with the hospital's own pictures when you have them.|Les exemples sont des dessins, pas des photographies. Remplacez-les par les images de l'hôpital dès que vous les avez.
Picture added|Image ajoutée
Filled in when you upload or choose a sample. Or paste an https:// address.|Rempli quand vous téléversez ou choisissez un exemple. Ou collez une adresse https://.
Start a WhatsApp chat|Démarrer une conversation WhatsApp
WhatsApp lets a hospital start a chat only with an approved message template, and only with patients who agreed to receive WhatsApp messages. After you send the template, the patient's reply opens a 24-hour window for normal messages.|WhatsApp n'autorise un hôpital à démarrer une conversation qu'avec un modèle de message approuvé, et seulement avec des patients ayant accepté de recevoir des messages WhatsApp. Après l'envoi du modèle, la réponse du patient ouvre une fenêtre de 24 heures pour les messages normaux.
Find a patient who agreed to WhatsApp messages|Chercher un patient ayant accepté les messages WhatsApp
No patient matches. A patient must have a phone number and have agreed to WhatsApp messages (see their record).|Aucun patient ne correspond. Un patient doit avoir un numéro de téléphone et avoir accepté les messages WhatsApp (voir sa fiche).
Start chat|Démarrer
New chat|Nouvelle conversation
Unarchive|Désarchiver
Block|Bloquer
Unblock|Débloquer
Moved back to the inbox|Remise dans la boîte de réception
Unblocked|Débloqué
Unblock this contact?|Débloquer ce contact ?
You will be able to write to them again.|Vous pourrez de nouveau lui écrire.
Block this contact?|Bloquer ce contact ?
Nothing will be sent to them, they get no automatic reply, and what they write is kept quietly in the archive without alerts. You can unblock them at any time. This is written to the audit log.|Rien ne lui sera envoyé, il ne reçoit aucune réponse automatique, et ce qu'il écrit est conservé discrètement dans les archives, sans alerte. Vous pouvez le débloquer à tout moment. Ceci est consigné dans le journal d'audit.
This contact is blocked. Nothing can be sent to them. Unblock them above to write again.|Ce contact est bloqué. Rien ne peut lui être envoyé. Débloquez-le ci-dessus pour lui écrire à nouveau.
Chat|Conversation
The Playground uses the AI provider chosen for the chatbot (for example Groq). What you type here is sent to that provider, so write test text only, never real patient details. Real patient messages are different: while the hospital safety setting is on, a person answers them.|Le Terrain d'essai utilise le fournisseur d'IA choisi pour l'assistant (par exemple Groq). Ce que vous saisissez ici lui est envoyé : écrivez uniquement du texte de test, jamais de vrais détails de patients. Les vrais messages de patients sont traités autrement : tant que le réglage de sécurité de l'hôpital est actif, une personne y répond.
Safety setting, a person answers every patient message|Réglage de sécurité : une personne répond à chaque message de patient
AI replies are switched off|Les réponses de l'IA sont désactivées
The AI had a problem|L'IA a rencontré un problème
The patient asked for a person|Le patient a demandé une personne
Possible medical emergency|Urgence médicale possible
A file or voice note arrived|Un fichier ou une note vocale est arrivé
Share a location|Partager un lieu
Share a contact|Partager un contact
Create a poll|Créer un sondage
Share an event|Partager un événement
Contact|Contact
Poll|Sondage
Event|Événement
Place name|Nom du lieu
Address (optional)|Adresse (facultatif)
Latitude|Latitude
Longitude|Longitude
Use my current position|Utiliser ma position actuelle
Your position could not be read. Type the numbers instead.|Votre position n'a pas pu être lue. Saisissez les nombres.
The patient receives the place and a map link. It is sent as text; a native map pin is not connected yet.|Le patient reçoit le lieu et un lien de carte. C'est envoyé en texte ; l'épingle de carte native n'est pas encore connectée.
Share only numbers that are meant to be public, such as the hospital's own lines. Do not share another patient's number.|Ne partagez que des numéros destinés à être publics, comme les lignes de l'hôpital. Ne partagez jamais le numéro d'un autre patient.
Answer|Réponse
Remove answer|Retirer la réponse
WhatsApp has no poll for business accounts. The patient answers by replying with the number, and answers are counted here.|WhatsApp n'offre pas de sondage aux comptes professionnels. Le patient répond avec le numéro et les réponses sont comptées ici.
Ends (optional)|Fin (facultatif)
Place (optional)|Lieu (facultatif)
Note (optional)|Note (facultatif)
WhatsApp has no event invitation for business accounts, so it is sent as a clear message.|WhatsApp n'a pas d'invitation d'événement pour les comptes professionnels : elle est envoyée sous forme de message clair.
Add as note|Ajouter comme note
Poll answers|Réponses au sondage
Remove star|Retirer l'étoile
Star this message|Marquer ce message d'une étoile
Starred messages|Messages étoilés
Nothing starred yet. Use the star under a message to find it here.|Rien n'est encore étoilé. Utilisez l'étoile sous un message pour le retrouver ici.
Pinned|Épinglée
Pin|Épingler
Unpin|Désépingler
Unpinned|Désépinglée
Pinned to the top of your list|Épinglée en haut de votre liste
Optical orders|Commandes d'optique
Collected|Retirées
New order|Nouvelle commande
New optical order|Nouvelle commande d'optique
Add order|Ajouter la commande
Order added|Commande ajoutée
Order updated|Commande mise à jour
Marked as ready. Now tell the patient.|Marquée comme prête. Prévenez maintenant le patient.
Glasses for|Lunettes pour
Phone on the order|Téléphone de la commande
Expected|Prévue
Sent to the lab|Envoyée au laboratoire
Mark as ready|Marquer comme prête
Mark as collected|Marquer comme retirée
Tell the patient|Prévenir le patient
Tell the patient again|Prévenir de nouveau le patient
No orders here|Aucune commande ici
Add an order when a patient orders glasses, so the assistant can answer and you can tell them when it is ready.|Ajoutez une commande lorsqu'un patient commande des lunettes : l'assistant pourra répondre et vous pourrez le prévenir quand elles seront prêtes.
When a patient asks the AI assistant whether their glasses are ready, it answers from this list, using the phone number on the order. Mark glasses as ready here, then tell the patient with the approved WhatsApp message.|Quand un patient demande à l'assistant IA si ses lunettes sont prêtes, il répond à partir de cette liste, grâce au numéro de téléphone de la commande. Marquez les lunettes comme prêtes ici, puis prévenez le patient avec le message WhatsApp approuvé.
Patient who will be contacted|Patient à prévenir
Search the patients. The glasses status is told to this phone number.|Cherchez le patient. L'état des lunettes est communiqué à ce numéro.
The name of the person who will wear them, for example a child.|Le nom de la personne qui les portera, par exemple un enfant.
What was ordered|Ce qui a été commandé
Expected on (optional)|Prévue le (facultatif)
Surgery status|État des interventions
Cases|Dossiers
Updates to send|Mises à jour à envoyer
Import from Excel|Importer depuis Excel
New case|Nouveau dossier
Edit surgery case|Modifier le dossier d'intervention
New surgery case|Nouveau dossier d'intervention
Import surgery cases|Importer des dossiers d'intervention
Use a CSV or Excel (.xlsx) file. The first row names the columns: EHR number, Name, Date of birth and Procedure are needed. Phone, Status, Date and Note are optional. A second upload updates the same cases instead of adding them twice.|Utilisez un fichier CSV ou Excel (.xlsx). La première ligne nomme les colonnes : numéro EHR, nom, date de naissance et intervention sont requis. Téléphone, statut, date et note sont facultatifs. Un second envoi met à jour les mêmes dossiers au lieu de les ajouter deux fois.
Save {n} cases|Enregistrer {n} dossiers
Cases imported|Dossiers importés
Saved. An update for the patient is waiting in Updates to send.|Enregistré. Une mise à jour pour le patient attend dans « Mises à jour à envoyer ».
A change of stage or date, or glasses becoming ready, appears here. Open the patient's chat and send the approved message (or this text within 24 hours of their last message), then press Sent. Nothing is sent from this list.|Un changement d'étape ou de date, ou des lunettes prêtes, apparaît ici. Ouvrez la conversation du patient et envoyez le message approuvé (ou ce texte dans les 24 heures suivant son dernier message), puis appuyez sur Envoyé. Rien n'est envoyé depuis cette liste.
Surgery is not booked here. This list lets the AI assistant and staff tell patients where their surgery stands. The assistant gives it only after the patient sends the EHR number and date of birth that match the registration. Costs and clinical details are never given by the assistant.|La chirurgie n'est pas réservée ici. Cette liste permet à l'assistant IA et au personnel d'informer les patients de l'avancement de leur intervention. L'assistant ne le donne qu'après que le patient a envoyé le numéro EHR et la date de naissance correspondant à l'enregistrement. Les coûts et les détails cliniques ne sont jamais donnés par l'assistant.
Surgery cases|Dossiers d'intervention
All stages|Toutes les étapes
Stage|Étape
Request registered|Demande enregistrée
Pre-operative assessment|Bilan pré-opératoire
Admitted|Admis(e)
Surgery done|Intervention réalisée
Procedure|Intervention
No surgery cases yet|Aucun dossier d'intervention
Add a case, or import the list from Excel.|Ajoutez un dossier, ou importez la liste depuis Excel.
EHR number|Numéro EHR
As registered. The patient will be asked for it.|Tel qu'enregistré. Le patient devra le fournir.
Date of birth|Date de naissance
As registered. The second check.|Tel qu'enregistré. Deuxième vérification.
Patient name|Nom du patient
Patient to inform|Patient à informer
Needed to tell the patient about changes. Search the patients.|Nécessaire pour informer le patient des changements. Cherchez le patient.
Surgery date and time (if set)|Date et heure de l'intervention (si fixées)
Message for the patient|Message pour le patient
Shown to the patient: what to bring, fasting, where to go. No costs, no clinical details.|Montré au patient : quoi apporter, jeûne, où se rendre. Ni coûts, ni détails cliniques.
Staff note (never shown to the patient)|Note du personnel (jamais montrée au patient)
Nothing waiting|Rien en attente
When a surgery stage, a date or a glasses order changes, the update to tell the patient appears here.|Quand une étape, une date ou une commande de lunettes change, la mise à jour à communiquer au patient apparaît ici.
Agreed|Accepté
Not agreed|Non accepté
Glasses|Lunettes
Copy text|Copier le texte
Text copied|Texte copié
Open chat|Ouvrir la conversation
Dismiss|Ignorer
Update recorded|Mise à jour enregistrée
Message calendar|Calendrier des messages
Feedback requests|Demandes d'avis
Greetings, eye-health tips and awareness days for the year. Edit the wording, then create a draft campaign. The campaign goes through the usual approval, and only patients who agreed to messages receive it. Nothing is sent from this page.|Vœux, conseils de santé oculaire et journées de sensibilisation de l'année. Modifiez le texte, puis créez une campagne brouillon. La campagne suit l'approbation habituelle et seuls les patients ayant accepté les messages la reçoivent. Rien n'est envoyé depuis cette page.
Calendar filled in|Calendrier rempli
Already up to date|Déjà à jour
Draft campaign created. It still needs approval before anything is sent.|Campagne brouillon créée. Elle doit encore être approuvée avant tout envoi.
Fill in the year|Remplir l'année
Nothing planned for this year|Rien de prévu cette année
Press Fill in the year to add the usual greetings, tips and awareness days.|Appuyez sur « Remplir l'année » pour ajouter les vœux, conseils et journées habituels.
Wording|Texte
Eye-health tip|Conseil santé oculaire
Awareness day|Journée de sensibilisation
Custom|Personnalisé
Campaign made|Campagne créée
Make campaign|Créer la campagne
Skip|Ignorer
Restore|Rétablir
Edit entry|Modifier l'entrée
New entry|Nouvelle entrée
Title (English)|Titre (anglais)
Ask patients how their visit was for a chosen period. Create the request, choose the audience and send it for approval in Campaigns. A patient's reply of 1 to 5 is counted in the Feedback page automatically.|Demandez aux patients comment s'est passée leur visite sur une période choisie. Créez la demande, choisissez le public et envoyez-la pour approbation dans Campagnes. La réponse d'un patient de 1 à 5 est comptée automatiquement dans la page Avis.
Draft created. Add the audience and send it for approval in Campaigns.|Brouillon créé. Ajoutez le public et envoyez-le pour approbation dans Campagnes.
No feedback requests yet|Aucune demande d'avis
Create one to ask patients to rate their visit.|Créez-en une pour demander aux patients de noter leur visite.
New request|Nouvelle demande
New feedback request|Nouvelle demande d'avis
For example: December visits|Par exemple : visites de décembre
Asked|Sollicités
Personal attention|Attention personnelle
Staff only. Never shown to the patient.|Réservé au personnel. Jamais montré au patient.
VIP patient|Patient VIP
Remove VIP|Retirer VIP
Mark as VIP|Marquer VIP
VIP removed|VIP retiré
Marked as VIP|Marqué VIP
A VIP's messages are marked high priority and the care coordinator is told when they write.|Les messages d'un VIP sont en priorité haute et le coordinateur est prévenu quand il écrit.
What the assistant remembers|Ce dont l'assistant se souvient
Nothing remembered yet.|Rien de mémorisé pour l'instant.
Name used|Prénom utilisé
Asked about|A demandé pour
Recent topics|Sujets récents
Erase memory|Effacer la mémoire
Memory erased|Mémoire effacée
Design system|Système de design
Year|Année
Get optical orders|Consulter les commandes de lunettes
Get surgery status|Consulter l'état d'une intervention
Create admission inquiry|Créer une demande d'admission
Create one from a ready-made starting point.|Créez-en un à partir d'un modèle prêt à l'emploi.
GPT-OSS 120B (best answers)|GPT-OSS 120B (meilleures réponses)
GPT-OSS 20B (faster)|GPT-OSS 20B (plus rapide)
Qwen 3.8 27B (alternative)|Qwen 3.8 27B (alternative)
requests|demandes
Administrative Director|Directeur administratif
Deputy Administrative Director|Directeur administratif adjoint
WHATSAPP_WABA_ID is needed to send templates to Meta and read their status.|WHATSAPP_WABA_ID est nécessaire pour envoyer les modèles à Meta et lire leur statut.
Needs a public HTTPS address.|Nécessite une adresse HTTPS publique.
A speech provider chosen under AI tasks|Un fournisseur de reconnaissance vocale choisi dans Tâches IA
Voice notes are stored and played. No transcript is made until a provider is set.|Les messages vocaux sont enregistrés et lisibles. Aucune transcription n'est faite tant qu'un fournisseur n'est pas choisi.
Runs reminders, campaigns, email, workflows, reply targets and clean-up notices.|Gère les rappels, campagnes, e-mails, workflows, objectifs de réponse et avis de nettoyage.
Engine: sqlite. Suitable for a pilot; PostgreSQL is recommended for production.|Moteur : sqlite. Convient pour un pilote ; PostgreSQL est recommandé en production.
Session login|Connexion de session
The default. Institutional cerulean on clean white.|Le thème par défaut. Bleu céruléen institutionnel sur blanc.
Neutral Graphite|Graphite neutre
Clean enterprise greys that let the figures stand out.|Des gris sobres qui mettent les chiffres en valeur.
Black borders and the strongest text, for low vision.|Bordures noires et texte le plus contrasté, pour la basse vision.
Device|Appareil
Automatic sending|Envoi automatique
Off by default. Only patients who agreed to messages, only within these hours (Cameroon time), each update once.|Désactivé par défaut. Uniquement les patients ayant accepté les messages, uniquement dans ces heures (heure du Cameroun), chaque mise à jour une seule fois.
Send updates automatically|Envoyer les mises à jour automatiquement
Until|Jusqu'à
A surgery message only says that there is an update. The patient replies STATUS and passes the EHR number and date of birth check to see it. Outside the 24-hour chat window an approved template is used: approve surgery_update_notice and optical_ready_notice in WhatsApp templates. Anything that cannot be sent stays in the list below.|Un message de chirurgie indique seulement qu'il y a du nouveau. Le patient répond STATUT et passe la vérification du numéro EHR et de la date de naissance pour le voir. Hors de la fenêtre de 24 heures, un modèle approuvé est utilisé : approuvez surgery_update_notice et optical_ready_notice dans les modèles WhatsApp. Ce qui ne peut pas être envoyé reste dans la liste ci-dessous.
Import from website|Importer depuis le site web
Import from the hospital website|Importer depuis le site web de l'hôpital
The pages of the website are read and saved as drafts. Nothing reaches patients until a person reads, approves and publishes each document. Prices should come from Services and Pricing, not from website text.|Les pages du site sont lues et enregistrées en brouillons. Rien n'atteint les patients tant qu'une personne n'a pas lu, approuvé et publié chaque document. Les prix doivent venir de Services et tarifs, pas du texte du site.
Website address|Adresse du site web
Read the website|Lire le site web
Done. Review the drafts in Documents.|Terminé. Relisez les brouillons dans Documents.
pages|pages
new|nouveau
already imported|déjà importé
saved as draft|enregistré en brouillon
duplicate content|contenu en double
This is the hospital's own website|Ceci est le site web de l'hôpital
Save as drafts|Enregistrer en brouillons
Pages saved as drafts|Pages enregistrées en brouillons
Start fresh|Repartir à zéro
Start a new conversation?|Démarrer une nouvelle conversation ?
This conversation is closed and kept in the history. When the patient writes next, a new conversation starts: the assistant does not see the earlier messages and greets them again.|Cette conversation est fermée et conservée dans l'historique. Quand le patient écrira de nouveau, une nouvelle conversation démarre : l'assistant ne voit pas les anciens messages et le salue à nouveau.
Closed. The patient's next message starts a new conversation.|Fermée. Le prochain message du patient démarre une nouvelle conversation.

The test call to Groq worked.|Le test d’appel vers Groq a fonctionné.
The test call failed: {x}|Le test d’appel a échoué : {x}
Test restore|Tester la restauration
Restore test passed. The backup matches.|Test de restauration réussi. La sauvegarde correspond.
Restore complete. Sign in again if asked.|Restauration terminée. Reconnectez-vous si on vous le demande.
The restore test found differences|Le test de restauration a trouvé des différences
Restore this backup?|Restaurer cette sauvegarde ?
ALL current data (conversations, patients, settings) is replaced by the data in this backup. Anything newer than the backup is lost. A safety backup of the current data is made first, and the file is tested before anything changes.|TOUTES les données actuelles (conversations, patients, paramètres) sont remplacées par celles de cette sauvegarde. Tout ce qui est plus récent est perdu. Une sauvegarde de sécurité des données actuelles est faite d'abord, et le fichier est testé avant tout changement.
Replace everything with this backup? This cannot be undone, except by restoring the safety backup.|Tout remplacer par cette sauvegarde ? Cette action est irréversible, sauf en restaurant la sauvegarde de sécurité.
Replace all data now|Remplacer toutes les données maintenant
Backups are not yet made on a schedule or copied to another place. Test restore checks a backup in a scratch copy and changes nothing. Restore replaces all current data and makes a safety backup first. On the free Render plan the backup files are lost when the service restarts, so download or copy important ones.|Les sauvegardes ne sont pas encore planifiées ni copiées ailleurs. Tester la restauration vérifie une sauvegarde dans une copie temporaire sans rien changer. Restaurer remplace toutes les données actuelles après une sauvegarde de sécurité. Sur l'offre gratuite de Render, les fichiers de sauvegarde sont perdus au redémarrage du service : copiez les plus importants.
PDF, Word, Excel, PowerPoint, CSV, text, or a scan or photo (PNG, JPG, TIFF), up to 15 MB. Scans are read with OCR on the server; check the text before publishing.|PDF, Word, Excel, PowerPoint, CSV, texte, ou un scan ou une photo (PNG, JPG, TIFF), jusqu'à 15 Mo. Les scans sont lus par OCR sur le serveur ; vérifiez le texte avant de publier.
Make a key|Créer une clé
Your backup key|Votre clé de sauvegarde
I have copied it|Je l'ai copiée
Download failed|Le téléchargement a échoué
Make a picture with AI|Créer une image avec l’IA
Find a photograph|Trouver une photographie
Describe the picture in a few words. Only these words are sent to the image service.|Décrivez l’image en quelques mots. Seuls ces mots sont envoyés au service d’images.
A few words, for example: optician eye test. Only these words are sent to the photo service.|Quelques mots, par exemple : examen de la vue chez l’opticien. Seuls ces mots sont envoyés au service de photos.
Words to search|Mots à chercher
Make picture|Créer l’image
Find photo|Trouver la photo
Another one|Une autre
No photo found: a drawing was used|Aucune photo trouvée : un dessin a été utilisé
Pictures|Images
Real photographs|Vraies photographies
Pictures made by AI|Images créées par l’IA
Built-in drawings|Dessins intégrés
No pictures|Aucune image
The AI chooses a picture for each section. Your colours are sent with the description.|L’IA choisit une image pour chaque section. Vos couleurs sont envoyées avec la description.
Real photographs need a photo service key on the server (PEXELS_API_KEY). Until then the built-in drawings are used.|Les vraies photographies demandent une clé de service de photos sur le serveur (PEXELS_API_KEY). D’ici là, les dessins intégrés sont utilisés.
Sending is live through {x}. Emails to patients are really delivered.|L’envoi est actif via {x}. Les courriels aux patients sont réellement envoyés.
Sending is simulated. Nothing leaves the server.|L’envoi est simulé. Rien ne quitte le serveur.
APP_MODE is demo. Use sandbox to send real email|APP_MODE est demo. Utilisez sandbox pour envoyer de vrais courriels
OUTBOUND_BULK_ENABLED is not true on the server|OUTBOUND_BULK_ENABLED n’est pas à true sur le serveur
No mail service is set: add EMAIL_API_PROVIDER, EMAIL_API_KEY and SMTP_FROM, or SMTP_HOST and SMTP_FROM|Aucun service de courriel : ajoutez EMAIL_API_PROVIDER, EMAIL_API_KEY et SMTP_FROM, ou SMTP_HOST et SMTP_FROM
Incoming email is off: no mailbox is connected (IMAP_HOST is empty). Sending works without it.|Le courriel entrant est désactivé : aucune boîte n’est connectée (IMAP_HOST est vide). L’envoi fonctionne sans lui.
`;
export const FR: Record<string, string> = {};
for (const line of SRC.trim().split('\n')) {
  const i = line.indexOf('|'), en = i < 0 ? line : line.slice(0, i);
  FR[en] = (i < 0 ? line : line.slice(i + 1)).replace(/ ([:;?!%»])/g, '\u00a0$1');
}
