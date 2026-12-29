"""The yearly message calendar: holiday greetings, eye-health tips and awareness days, with wording staff can edit. Nothing is sent from here:
staff make a campaign from an entry, and the campaign goes through the usual approval."""
from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import MessageOccasion

HOSPITAL = "Magrabi ICO Cameroon Eye Institute"


def nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    d = date(year, month, 1)
    d += timedelta(days=(weekday - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def entries(year: int) -> list[dict]:
    H = lambda d, te, tf, xe, xf: {"date": d, "kind": "holiday", "title_en": te, "title_fr": tf, "text_en": xe, "text_fr": xf}  # noqa: E731
    A = lambda d, te, tf, xe, xf: {"date": d, "kind": "awareness", "title_en": te, "title_fr": tf, "text_en": xe, "text_fr": xf}  # noqa: E731
    T = lambda d, te, tf, xe, xf: {"date": d, "kind": "tip", "title_en": te, "title_fr": tf, "text_en": xe, "text_fr": xf}  # noqa: E731
    out = [
        H(date(year, 1, 1), "New Year", "Nouvel An", f"Happy New Year! The whole team at the {HOSPITAL} wishes you and your family good health and clear sight in {year}.",
          f"Bonne année {year} ! Toute l'équipe de l'{HOSPITAL} vous souhaite, à vous et à votre famille, une excellente santé et une vue claire."),
        H(date(year, 2, 11), "Youth Day", "Fête de la Jeunesse", "Happy Youth Day! Healthy eyes help young people learn and grow. Remember a regular eye check for your children.",
          "Bonne Fête de la Jeunesse ! De bons yeux aident les jeunes à apprendre et à grandir. Pensez à un contrôle régulier de la vue de vos enfants."),
        H(date(year, 3, 8), "Women's Day", "Journée de la Femme", f"Happy International Women's Day from the {HOSPITAL}. Take a moment to look after your own eyes too.",
          f"Bonne Journée internationale de la Femme de la part de l'{HOSPITAL}. Prenez aussi un moment pour prendre soin de vos yeux."),
        H(date(year, 5, 1), "Labour Day", "Fête du Travail", "Happy Labour Day! If you work long hours on a screen, rest your eyes often.",
          "Bonne Fête du Travail ! Si vous travaillez longtemps sur écran, reposez souvent vos yeux."),
        H(date(year, 5, 20), "National Day", "Fête nationale", f"Happy National Day, Cameroon! The {HOSPITAL} wishes you a peaceful celebration.",
          f"Bonne Fête nationale, Cameroun ! L'{HOSPITAL} vous souhaite une célébration paisible."),
        H(date(year, 8, 15), "Assumption", "Assomption", f"Happy Assumption Day from the {HOSPITAL}.", f"Joyeuse fête de l'Assomption de la part de l'{HOSPITAL}."),
        H(date(year, 12, 25), "Christmas", "Noël", f"Merry Christmas! The {HOSPITAL} wishes you and your loved ones joy, peace and good health.",
          f"Joyeux Noël ! L'{HOSPITAL} vous souhaite, à vous et à vos proches, joie, paix et bonne santé."),
        A(nth_weekday(year, 3, 0, 2), "World Glaucoma Week", "Semaine mondiale du glaucome", "It is World Glaucoma Week. Glaucoma can damage sight without any pain. A regular eye check can find it early. Call us to book yours.",
          "C'est la Semaine mondiale du glaucome. Le glaucome peut abîmer la vue sans aucune douleur. Un contrôle régulier permet de le détecter tôt. Appelez-nous pour prendre rendez-vous."),
        A(nth_weekday(year, 10, 3, 2), "World Sight Day", "Journée mondiale de la vue", "It is World Sight Day. Love your eyes: have a check-up this month. Write to us to book an appointment.",
          "C'est la Journée mondiale de la vue. Aimez vos yeux : faites un contrôle ce mois-ci. Écrivez-nous pour prendre rendez-vous."),
        A(date(year, 11, 14), "World Diabetes Day", "Journée mondiale du diabète", "It is World Diabetes Day. If you have diabetes, a yearly eye check protects your sight. Contact us to book.",
          "C'est la Journée mondiale du diabète. Si vous êtes diabétique, un contrôle des yeux chaque année protège votre vue. Contactez-nous pour prendre rendez-vous."),
    ]
    tips = [
        ("Rest your eyes", "Reposez vos yeux", "Tip: every 20 minutes on a screen, look at something far away for 20 seconds.", "Conseil : toutes les 20 minutes devant un écran, regardez au loin pendant 20 secondes."),
        ("Sun protection", "Protection du soleil", "Tip: wear sunglasses that block UV rays when you are in strong sun.", "Conseil : portez des lunettes de soleil qui bloquent les UV quand le soleil est fort."),
        ("Children's eyes", "Les yeux des enfants", "Tip: children should have their sight checked before school starts, even if they say they see well.", "Conseil : faites contrôler la vue des enfants avant la rentrée, même s'ils disent bien voir."),
        ("Do not rub your eyes", "Ne frottez pas vos yeux", "Tip: avoid rubbing your eyes. Wash your hands before touching them.", "Conseil : évitez de frotter vos yeux. Lavez-vous les mains avant de les toucher."),
        ("Regular check-ups", "Contrôles réguliers", "Tip: a regular eye check can find problems before you notice them.", "Conseil : un contrôle régulier peut détecter des problèmes avant que vous ne les remarquiez."),
        ("Diabetes and eyes", "Diabète et yeux", "Tip: if you have diabetes, keep your yearly eye appointment.", "Conseil : si vous êtes diabétique, gardez votre rendez-vous annuel pour les yeux."),
        ("Good light for reading", "Bonne lumière pour lire", "Tip: read and study in good light to reduce tired eyes.", "Conseil : lisez et étudiez avec une bonne lumière pour réduire la fatigue des yeux."),
        ("Eye protection at work", "Protection des yeux au travail", "Tip: wear eye protection for dusty or risky work.", "Conseil : portez une protection pour les travaux poussiéreux ou à risque."),
        ("Your glasses", "Vos lunettes", "Tip: clean your glasses with a soft cloth and keep them in a case.", "Conseil : nettoyez vos lunettes avec un chiffon doux et rangez-les dans un étui."),
        ("Eye redness or pain", "Rougeur ou douleur", "Tip: sudden pain, loss of sight or a red painful eye needs a doctor quickly. Come to the hospital or call us.", "Conseil : une douleur soudaine, une baisse de vue ou un œil rouge et douloureux nécessitent un médecin rapidement. Venez à l'hôpital ou appelez-nous."),
        ("Healthy food", "Alimentation saine", "Tip: fruits and green leafy vegetables are good for general health, including your eyes.", "Conseil : les fruits et les légumes verts sont bons pour la santé en général, y compris pour vos yeux."),
        ("Rest at night", "Le repos la nuit", "Tip: enough sleep rests your eyes. Try to switch off screens before bed.", "Conseil : un sommeil suffisant repose vos yeux. Essayez d'éteindre les écrans avant de dormir."),
    ]
    for i, (te, tf, xe, xf) in enumerate(tips):
        out.append(T(date(year, i + 1, 5), te, tf, xe, xf))
    return out


def seed(db: Session, year: int) -> int:
    """Add the year's entries that are not there yet. Safe to run again; entries staff edited or removed are not touched or re-added by title+date."""
    have = {(o.occasion_date, o.title_en) for o in db.scalars(select(MessageOccasion).where(MessageOccasion.occasion_date >= date(year, 1, 1), MessageOccasion.occasion_date <= date(year, 12, 31)))}
    added = 0
    for e in entries(year):
        if (e["date"], e["title_en"]) in have:
            continue
        db.add(MessageOccasion(occasion_date=e["date"], kind=e["kind"], title_en=e["title_en"], title_fr=e["title_fr"], text_en=e["text_en"], text_fr=e["text_fr"]))
        added += 1
    return added
