"""Patient-facing fixed texts (EN/FR). Fixed wording is used wherever accuracy matters more than fluency."""
from __future__ import annotations

M: dict[str, dict[str, str]] = {
    "disclosure": {
        "en": "You are chatting with the {hospital} AI assistant. I can help with information, prices and appointments, and I can connect you to our staff at any time (just write \"agent\").",
        "fr": "Vous échangez avec l'assistant IA de {hospital}. Je peux vous renseigner sur nos services, nos tarifs et les rendez-vous, et vous mettre en relation avec notre personnel à tout moment (écrivez « agent »).",
    },
    "greeting": {"en": "Hello! How can I help you today?", "fr": "Bonjour ! Comment puis-je vous aider aujourd'hui ?"},
    "opener": {"en": "Hello! Of course, I'd be glad to help. What would you like to know? I can tell you about consultation prices, opening hours, where we are, our services, or help you book an appointment.",
               "fr": "Bonjour ! Avec plaisir. Que souhaitez-vous savoir ? Je peux vous renseigner sur les tarifs de consultation, les horaires, notre adresse, nos services, ou vous aider à prendre rendez-vous."},
    "thanks": {"en": "You're welcome. Is there anything else I can help you with?",
               "fr": "Je vous en prie. Puis-je vous aider pour autre chose ?"},
    "emergency": {
        "en": "This may be an eye emergency. Please come to the hospital immediately or go to the nearest emergency service — do not wait for a reply here. I am alerting our staff now.",
        "fr": "Il peut s'agir d'une urgence oculaire. Veuillez vous rendre immédiatement à l'hôpital ou au service d'urgence le plus proche — n'attendez pas de réponse ici. J'alerte notre personnel maintenant.",
    },
    "injection": {
        "en": "I can only help with questions about the hospital, its services, prices and appointments. What would you like to know?",
        "fr": "Je peux uniquement vous aider pour les questions concernant l'hôpital, ses services, ses tarifs et les rendez-vous. Que souhaitez-vous savoir ?",
    },
    "handoff": {
        "en": "I'm transferring you to a member of our team. Someone will reply here as soon as possible.",
        "fr": "Je vous mets en relation avec un membre de notre équipe. Une personne vous répondra ici dès que possible.",
    },
    "clinical": {
        "en": "I'm not able to give medical advice, a diagnosis or treatment recommendations — only our eye-care professionals can do that after examining you. I'm passing your question to our staff. Would you also like to book a consultation?",
        "fr": "Je ne peux pas donner d'avis médical, de diagnostic ni de recommandation de traitement — seuls nos professionnels de santé oculaire peuvent le faire après vous avoir examiné. Je transmets votre question à notre personnel. Souhaitez-vous aussi prendre rendez-vous pour une consultation ?",
    },
    "clarify": {
        "en": "I'm sorry, I don't have approved information to answer that yet. Could you rephrase or give me a bit more detail? You can also write \"agent\" to reach our staff.",
        "fr": "Désolé, je n'ai pas encore d'information validée pour répondre à cela. Pouvez-vous reformuler ou préciser votre demande ? Vous pouvez aussi écrire « agent » pour joindre notre personnel.",
    },
    "no_answer_handoff": {
        "en": "I don't have approved information to answer this, so I'm passing your question to our staff. Someone will reply here as soon as possible.",
        "fr": "Je n'ai pas d'information validée pour répondre à cette question ; je la transmets à notre personnel. Une personne vous répondra ici dès que possible.",
    },
    "integration_down": {
        "en": "I'm sorry, I can't reach the hospital system right now, so I have NOT made any change. I'm passing your request to our staff, who will follow up here.",
        "fr": "Désolé, je n'arrive pas à joindre le système de l'hôpital pour le moment ; je n'ai donc effectué AUCUNE modification. Je transmets votre demande à notre personnel, qui vous répondra ici.",
    },
    "price_header": {"en": "Here are the current approved prices:", "fr": "Voici les tarifs approuvés en vigueur :"},
    "price_assessment": {"en": "price set after individual assessment", "fr": "tarif fixé après évaluation individuelle"},
    "price_estimate": {"en": "estimate", "fr": "estimation"},
    "price_demo": {"en": "DEMO DATA — illustrative prices, not official hospital tariffs.",
                   "fr": "DONNÉES DE DÉMONSTRATION — tarifs illustratifs, non officiels."},
    "price_not_found": {
        "en": "I couldn't find an approved price for that. Which service or consultation do you mean? (I never estimate hospital charges.)",
        "fr": "Je n'ai pas trouvé de tarif approuvé pour cela. De quel service ou de quelle consultation s'agit-il ? (Je ne donne jamais d'estimation de tarif.)",
    },
    "services_header": {"en": "Our services include:", "fr": "Nos services comprennent :"},
    "services_none": {"en": "I couldn't find services for that department.", "fr": "Je n'ai pas trouvé de services pour ce département."},
    "ask_department": {"en": "Which service would you like an appointment for?\n{options}",
                       "fr": "Pour quel service souhaitez-vous un rendez-vous ?\n{options}"},
    "slots": {"en": "Available appointments for {department}:\n{options}\nReply with the number of your choice, or tell me another date.",
              "fr": "Rendez-vous disponibles pour {department} :\n{options}\nRépondez avec le numéro de votre choix, ou indiquez une autre date."},
    "no_slots": {"en": "There are no available appointments for {department} in the 7 days from {date}. Which other date would suit you?",
                 "fr": "Aucun rendez-vous n'est disponible pour {department} dans les 7 jours à partir du {date}. Quelle autre date vous conviendrait ?"},
    "ask_name": {"en": "What is the full name of the patient?", "fr": "Quel est le nom complet du patient ?"},
    "confirm_booking": {
        "en": "Please confirm this appointment:\n• Patient: {name}\n• Service: {department}\n• When: {slot}\nReply YES to confirm or NO to cancel.",
        "fr": "Merci de confirmer ce rendez-vous :\n• Patient : {name}\n• Service : {department}\n• Date : {slot}\nRépondez OUI pour confirmer ou NON pour annuler.",
    },
    "booked": {
        "en": "Your appointment is confirmed.\n• Reference: {ref}\n• Patient: {name}\n• When: {slot}\nPlease arrive 15 minutes early and keep this reference.",
        "fr": "Votre rendez-vous est confirmé.\n• Référence : {ref}\n• Patient : {name}\n• Date : {slot}\nMerci d'arriver 15 minutes à l'avance et de conserver cette référence.",
    },
    "slot_taken": {"en": "Sorry, that slot has just been taken, so nothing was booked.",
                   "fr": "Désolé, ce créneau vient d'être pris ; aucun rendez-vous n'a été enregistré."},
    "flow_cancelled": {"en": "No problem — I've stopped that request and nothing was changed. How else can I help?",
                       "fr": "Très bien — j'ai interrompu cette demande et rien n'a été modifié. Comment puis-je vous aider ?"},
    "flow_retry": {"en": "Sorry, I didn't understand.", "fr": "Désolé, je n'ai pas compris."},
    "otp_sent": {
        "en": "To protect your information, I need to verify your identity. A 6-digit code has been sent to the phone number registered in your hospital record. Please type the code here.",
        "fr": "Pour protéger vos informations, je dois vérifier votre identité. Un code à 6 chiffres a été envoyé au numéro de téléphone enregistré dans votre dossier. Veuillez saisir ce code ici.",
    },
    "otp_prompt": {"en": "Please type the 6-digit code.", "fr": "Veuillez saisir le code à 6 chiffres."},
    "otp_invalid": {"en": "That code is not correct. Please try again.", "fr": "Ce code est incorrect. Veuillez réessayer."},
    "otp_failed": {
        "en": "I couldn't verify your identity, so I can't show or change appointment details here. I'm passing your request to our staff.",
        "fr": "Je n'ai pas pu vérifier votre identité ; je ne peux donc pas afficher ni modifier de rendez-vous ici. Je transmets votre demande à notre personnel.",
    },
    "appts_header": {"en": "Your upcoming appointments:", "fr": "Vos prochains rendez-vous :"},
    "appts_none": {"en": "I can't find any upcoming appointment linked to this contact.",
                   "fr": "Je ne trouve aucun rendez-vous à venir associé à ce contact."},
    "cancel_select": {"en": "Which appointment would you like to cancel?\n{options}\nReply with the number.",
                      "fr": "Quel rendez-vous souhaitez-vous annuler ?\n{options}\nRépondez avec le numéro."},
    "cancel_confirm": {"en": "Cancel appointment {ref} ({slot})? Reply YES to confirm or NO to keep it.",
                       "fr": "Annuler le rendez-vous {ref} ({slot}) ? Répondez OUI pour confirmer ou NON pour le conserver."},
    "cancelled": {"en": "Appointment {ref} has been cancelled.", "fr": "Le rendez-vous {ref} a été annulé."},
    "complaint_ask": {"en": "I'm sorry to hear that. Please describe what happened, and I will register your complaint.",
                      "fr": "Je suis désolé de l'apprendre. Veuillez décrire ce qui s'est passé et j'enregistrerai votre réclamation."},
    "complaint_ack": {
        "en": "Thank you. Your complaint has been registered under reference {ref} and sent to the responsible team, who will contact you.",
        "fr": "Merci. Votre réclamation a été enregistrée sous la référence {ref} et transmise à l'équipe responsable, qui vous contactera.",
    },
    "resched_select": {"en": "Which appointment would you like to move?\n{options}\nReply with the number.",
                       "fr": "Quel rendez-vous souhaitez-vous déplacer ?\n{options}\nRépondez avec le numéro."},
    "resched_slots": {"en": "New times available for appointment {ref} ({department}):\n{options}\nReply with the number of your choice, or tell me another date.",
                      "fr": "Nouveaux créneaux disponibles pour le rendez-vous {ref} ({department}) :\n{options}\nRépondez avec le numéro de votre choix, ou indiquez une autre date."},
    "resched_confirm": {"en": "Move appointment {ref} from {old} to {new}? Reply YES to confirm or NO to keep the current time.",
                        "fr": "Déplacer le rendez-vous {ref} du {old} au {new} ? Répondez OUI pour confirmer ou NON pour conserver l'horaire actuel."},
    "rescheduled": {"en": "Done. Appointment {ref} is now on {new}.", "fr": "C'est fait. Le rendez-vous {ref} est désormais fixé au {new}."},
    "survey_ask": {"en": "Thank you for contacting {hospital}. How satisfied are you with the help you received? Reply with a number from 1 (very dissatisfied) to 5 (very satisfied).",
                   "fr": "Merci d'avoir contacté {hospital}. Êtes-vous satisfait(e) de l'aide reçue ? Répondez par un chiffre de 1 (très insatisfait) à 5 (très satisfait)."},
    "survey_thanks": {"en": "Thank you for your feedback.", "fr": "Merci pour votre retour."},
    "opt_out_ack": {"en": "You will no longer receive reminders or notifications from us. Reply START to receive them again.",
                    "fr": "Vous ne recevrez plus de rappels ni de notifications de notre part. Répondez START pour les recevoir à nouveau."},
    "opt_in_ack": {"en": "Reminders and notifications are switched on again.", "fr": "Les rappels et notifications sont réactivés."},
    "reminder": {"en": "Reminder from {hospital}: appointment {ref} for {name} on {slot}. Please arrive 15 minutes early. Reply STOP to stop reminders.",
                 "fr": "Rappel de {hospital} : rendez-vous {ref} pour {name} le {slot}. Merci d'arriver 15 minutes à l'avance. Répondez STOP pour ne plus recevoir de rappels."},
    "ticket_update": {"en": "Update on your complaint {ref}: status is now \"{status}\".",
                      "fr": "Mise à jour de votre réclamation {ref} : statut « {status} »."},
    "rate_limited": {"en": "You are sending messages very quickly. Please wait a moment and try again.",
                     "fr": "Vous envoyez des messages très rapidement. Veuillez patienter un instant et réessayer."},
    "ai_paused": {
        "en": "Thank you for your message. Our team will reply here as soon as possible.",
        "fr": "Merci pour votre message. Notre équipe vous répondra ici dès que possible.",
    },
}

DAYS = {"en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], "fr": ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]}
AT = {"en": "at", "fr": "à"}


M.update({
    "greeting_back": {"en": "Hello {name}, good to hear from you again! How can I help you today?", "fr": "Bonjour {name}, ravi de vous retrouver ! Comment puis-je vous aider aujourd'hui ?"},
    "closing": {"en": "Alright. Thank you for contacting us, and take care. You can write to us again at any time.",
                "fr": "Très bien. Merci de nous avoir contactés, et prenez soin de vous. N'hésitez pas à nous réécrire à tout moment."},
    "name_retry": {"en": "I need the patient's first name and surname, for example \"Marie Ngono\".",
                   "fr": "Il me faut le prénom et le nom du patient, par exemple « Marie Ngono »."},
    "flow_resume": {"en": "Now, back to your request:", "fr": "Revenons maintenant à votre demande :"},
    "optical_none": {"en": "I cannot see any glasses order under this phone number. If the order was placed with another number, or you have your receipt, write \"agent\" and our optical shop team will check for you.",
                     "fr": "Je ne vois aucune commande de lunettes associée à ce numéro. Si la commande a été faite avec un autre numéro, ou si vous avez votre reçu, écrivez « agent » et notre équipe de la boutique d'optique vérifiera pour vous."},
    "optical_ready": {"en": "Good news: the glasses for {who} are ready. You can collect them at the optical shop (reference {ref}). Please bring your receipt.",
                      "fr": "Bonne nouvelle : les lunettes de {who} sont prêtes. Vous pouvez venir les retirer à la boutique d'optique (référence {ref}). Pensez à apporter votre reçu."},
    "optical_pending": {"en": "The glasses for {who} (reference {ref}) are not ready yet; they are being prepared.{when} We will let you know as soon as they are ready.",
                        "fr": "Les lunettes de {who} (référence {ref}) ne sont pas encore prêtes ; elles sont en préparation.{when} Nous vous préviendrons dès qu'elles seront prêtes."},
    "optical_when": {"en": " Expected around {date}.", "fr": " Prévues vers le {date}."},
    "admission_name": {"en": "I can pass your request to our admissions team. What is the full name of the patient who needs the procedure?",
                       "fr": "Je peux transmettre votre demande à notre service des admissions. Quel est le nom complet du patient concerné ?"},
    "admission_procedure": {"en": "Which operation or procedure is it for (for example cataract surgery)?",
                            "fr": "De quelle opération ou intervention s'agit-il (par exemple la chirurgie de la cataracte) ?"},
    "admission_period": {"en": "When would the patient like to come (a date, a week or a month)? If you do not know yet, just say \"not sure\".",
                         "fr": "Quand le patient souhaiterait-il venir (une date, une semaine ou un mois) ? Si vous ne savez pas encore, répondez « je ne sais pas »."},
    "admission_ack": {"en": "Thank you. I have passed your request to our admissions team (reference {ref}). They will contact you on this number to explain the next steps, the date and the costs. I cannot give a date or confirm the admission myself.",
                      "fr": "Merci. J'ai transmis votre demande à notre service des admissions (référence {ref}). Ils vous contacteront sur ce numéro pour vous expliquer les prochaines étapes, la date et les coûts. Je ne peux pas fixer de date ni confirmer l'admission moi-même."},
})
M["flow_retry"] = {"en": "I didn't quite catch that.", "fr": "Je n'ai pas bien saisi."}
M["clarify"] = {"en": "I'm not sure I understand. Could you give me a few more details? You can also write \"agent\" and one of our team will take over.",
                "fr": "Je ne suis pas sûr de bien comprendre. Pouvez-vous me donner un peu plus de détails ? Vous pouvez aussi écrire « agent » et un membre de notre équipe prendra le relais."}


M.update({
    "status_ask_ehr": {"en": "I can tell you where your surgery file stands. First, for your safety, please send your EHR number (the patient number on your registration card).",
                       "fr": "Je peux vous dire où en est votre dossier d'intervention. D'abord, pour votre sécurité, merci de m'envoyer votre numéro de dossier EHR (le numéro patient de votre carte d'enregistrement)."},
    "status_ask_dob": {"en": "Thank you. Now your date of birth, for example 14/03/1985.", "fr": "Merci. Maintenant votre date de naissance, par exemple 14/03/1985."},
    "status_found": {"en": "Thank you, I found your file. Here is where it stands:\n{text}\nFor costs or any medical question, our team will answer you directly. Is there anything else I can help with?",
                     "fr": "Merci, j'ai trouvé votre dossier. Voici où il en est :\n{text}\nPour les coûts ou toute question médicale, notre équipe vous répondra directement. Puis-je vous aider pour autre chose ?"},
    "status_not_found": {"en": "I could not match those details to a file. Please check them and try again, or write \"agent\" and the admissions team will help you.",
                         "fr": "Je n'ai pas pu associer ces informations à un dossier. Vérifiez-les et réessayez, ou écrivez « agent » et le service des admissions vous aidera."},
    "status_locked": {"en": "For your safety I cannot check more details here right now. I am passing you to the admissions team, who will help you.",
                      "fr": "Pour votre sécurité, je ne peux pas vérifier d'autres informations ici pour le moment. Je vous passe le service des admissions, qui vous aidera."},
})


# Small talk. Each has a second wording ("_again") so the patient never gets the same line twice in a row.
M.update({
    "how_are_you": {"en": "I'm doing well, thank you for asking! How about you? Tell me what I can help you with.",
                    "fr": "Je vais bien, merci de demander ! Et vous ? Dites-moi comment je peux vous aider."},
    "how_are_you_again": {"en": "Still doing fine, thank you! Is there something about the hospital I can help you with, like prices, opening hours or an appointment?",
                          "fr": "Toujours bien, merci ! Puis-je vous renseigner sur l'hôpital : les tarifs, les horaires ou un rendez-vous ?"},
    "who_are_you": {"en": "I'm the {hospital} AI assistant, not a person. I can help with services, prices, opening hours and appointments. If you'd rather talk to our staff, just write \"agent\".",
                    "fr": "Je suis l'assistant IA de {hospital}, pas une personne. Je peux vous aider pour les services, les tarifs, les horaires et les rendez-vous. Pour parler à notre personnel, écrivez « agent »."},
    "who_are_you_again": {"en": "I'm an automated assistant for {hospital}. Write \"agent\" whenever you want a member of our team.",
                          "fr": "Je suis un assistant automatique de {hospital}. Écrivez « agent » quand vous souhaitez parler à un membre de notre équipe."},
    "ack": {"en": "Great. Is there anything else you'd like to know?", "fr": "Parfait. Souhaitez-vous savoir autre chose ?"},
    "ack_again": {"en": "Sure. I'm here if you have another question.", "fr": "Très bien. Je suis là si vous avez une autre question."},
    "bye": {"en": "Goodbye, and take care. Write to us again any time.", "fr": "Au revoir, prenez soin de vous. Écrivez-nous quand vous voulez."},
    "bye_again": {"en": "Bye for now!", "fr": "À bientôt !"},
    "greeting_again": {"en": "Hi again! What can I help you with: prices, opening hours, our location or an appointment?",
                       "fr": "Rebonjour ! Que puis-je faire pour vous : les tarifs, les horaires, notre adresse ou un rendez-vous ?"},
    "opener_again": {"en": "Go ahead, what is your question?", "fr": "Je vous écoute, quelle est votre question ?"},
    "thanks_again": {"en": "My pleasure!", "fr": "Avec plaisir !"},
})


def msg(key: str, lang: str, **kw) -> str:
    text = M[key].get(lang) or M[key]["en"]
    return text.format(**kw) if kw else text
