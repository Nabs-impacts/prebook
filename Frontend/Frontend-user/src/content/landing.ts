export interface TextRun {
  text: string;
  emphasis?: boolean;
}

export interface TitleRun {
  text: string;
  highlight?: boolean;
}

export type TitleLine = TitleRun[];

export interface LandingCreator {
  name: string;
  avatarUrl: string;
  verified: boolean;
  followersLabel: string;
}

export interface LandingProduct {
  name: string;
  highlightWords: string[];
  brandMark: string;
}

export interface LandingHero {
  titleLines: TitleLine[];
  subtitle: string;
  bullets: string[];
  ctaLabel: string;
  headerCtaLabel: string;
  videoHint: string;
  videoPlayLabel: string;
}

export interface LandingPathStep {
  title: string;
  value: string;
}

export interface LandingPath {
  titleBefore: string;
  titleAfter: string;
  steps: LandingPathStep[];
}

export interface LandingBonus {
  emoji: string;
  title: string;
  description: TextRun[];
  value: string;
}

export interface LandingBonuses {
  title: string;
  items: LandingBonus[];
}

export interface LandingPricing {
  valueTotalLabel: string;
  valueTotal: string;
  priceLabel: string;
  priceLines: string[];
  ctaLabel: string;
  guarantee: string | null;
  urgencyTemplate: string;
  disclaimer: string;
  paymentsDisabled: string;
}

export interface LandingCheckout {
  title: string;
  description: string;
  nameLabel: string;
  namePlaceholder: string;
  emailLabel: string;
  emailPlaceholder: string;
  submitTemplate: string;
  submittingLabel: string;
  validationError: string;
  genericError: string;
  closeLabel: string;
  secureNote: string;
}

export interface LandingTestimonial {
  src: string;
  alt: string;
  width: number;
  height: number;
}

export interface LandingSocialProof {
  title: string;
  countCaption: string;
  testimonials: LandingTestimonial[];
  previousLabel: string;
  nextLabel: string;
  slideLabelTemplate: string;
  dotLabelTemplate: string;
}

export interface LandingStrongMessage {
  titleLines: TitleLine[];
  paragraphs: TextRun[][];
  ctaLabel: string;
}

export interface LandingFaqItem {
  question: string;
  answer: string;
}

export interface LandingFaq {
  title: string;
  items: LandingFaqItem[];
}

export interface LandingFooterLink {
  label: string;
  href: string;
}

export interface LandingFooter {
  links: LandingFooterLink[];
}

export interface LandingLegalPage {
  title: string;
  paragraphs: string[];
}

export interface LandingLegal {
  mentions: LandingLegalPage;
  cgv: LandingLegalPage;
}

export interface LandingContent {
  status: "provisional";
  creator: LandingCreator;
  product: LandingProduct;
  hero: LandingHero;
  path: LandingPath;
  bonuses: LandingBonuses;
  pricing: LandingPricing;
  socialProof: LandingSocialProof;
  strongMessage: LandingStrongMessage;
  faq: LandingFaq;
  checkout: LandingCheckout;
  footer: LandingFooter;
  legal: LandingLegal;
}

export const provisionalLandingContent: LandingContent = {
  status: "provisional",
  creator: {
    name: "Nom du créateur",
    avatarUrl: "/placeholders/avatar.svg",
    verified: true,
    followersLabel: "100K followers",
  },
  product: {
    name: "LE GUIDE PROVISOIRE",
    highlightWords: ["GUIDE"],
    brandMark: "PB",
  },
  hero: {
    titleLines: [
      [{ text: "LE GUIDE QUI" }],
      [{ text: "TE " }, { text: "REMET", highlight: true }],
      [{ text: "SUR TA" }],
      [{ text: "ROUTE", highlight: true }],
    ],
    subtitle:
      "Une méthode claire, des étapes concrètes et un plan d'action pour avancer sans t'éparpiller.",
    bullets: ["📘 Ebook complet", "⚡ Lecture rapide", "🔒 Accès à vie"],
    ctaLabel: "Je veux ma copie",
    headerCtaLabel: "Trouver ma voie",
    videoHint: "Regarde la présentation avant de commencer.",
    videoPlayLabel: "Lire la vidéo de présentation",
  },
  path: {
    titleBefore: "Dans",
    titleAfter: ", tu sauras :",
    steps: [
      {
        title: "Clarifier ton point de départ et ce que tu veux vraiment.",
        value: "89 €",
      },
      {
        title: "Choisir la bonne direction sans te laisser distraire.",
        value: "79 €",
      },
      {
        title: "Construire un plan simple, réaliste et tenable.",
        value: "69 €",
      },
      {
        title: "Passer à l'action avec des repères concrets.",
        value: "59 €",
      },
      {
        title: "Mesurer tes progrès et ajuster le cap.",
        value: "49 €",
      },
    ],
  },
  bonuses: {
    title: "Tu reçois aussi",
    items: [
      {
        emoji: "🎧",
        title: "Le bonus audio",
        description: [
          { text: "Écoute l'essentiel de la méthode en " },
          { text: "20 minutes", emphasis: true },
          { text: ", même en déplacement." },
        ],
        value: "39 €",
      },
      {
        emoji: "🗂️",
        title: "Le carnet d'action",
        description: [
          { text: "Des fiches simples à imprimer pour passer " },
          { text: "de l'idée au résultat", emphasis: true },
          { text: "." },
        ],
        value: "29 €",
      },
    ],
  },
  pricing: {
    valueTotalLabel: "Valeur totale",
    valueTotal: "413 €",
    priceLabel: "Ton prix",
    priceLines: ["Accès à vie", "Paiement unique"],
    ctaLabel: "Tout commence ici",
    guarantee: "Remboursé sous 7 jours",
    urgencyTemplate: "Obtiens ton accès à {price}",
    disclaimer: "Le prix actuel ne sera pas maintenu indéfiniment.",
    paymentsDisabled: "Les paiements sont temporairement désactivés.",
  },
  checkout: {
    title: "Reçois ton accès",
    description:
      "Renseigne ton nom et ton email pour recevoir ton ebook après le paiement.",
    nameLabel: "Nom complet",
    namePlaceholder: "Ton nom",
    emailLabel: "Adresse email",
    emailPlaceholder: "toi@exemple.com",
    submitTemplate: "Payer {price}",
    submittingLabel: "Redirection en cours...",
    validationError: "Veuillez renseigner votre nom et votre email.",
    genericError: "Impossible de créer la commande pour le moment.",
    closeLabel: "Fermer",
    secureNote:
      "Paiement sécurisé. Ton lien de téléchargement personnel est envoyé par email.",
  },
  socialProof: {
    title: "Ils ne sont plus perdus",
    countCaption: "personnes ont déjà rejoint l'aventure",
    previousLabel: "Témoignage précédent",
    nextLabel: "Témoignage suivant",
    slideLabelTemplate: "Témoignage {index} sur {total}",
    dotLabelTemplate: "Aller au témoignage {index}",
    testimonials: [
      {
        src: "/placeholders/testimonial-1.svg",
        alt: "Visuel de témoignage provisoire",
        width: 720,
        height: 960,
      },
      {
        src: "/placeholders/testimonial-2.svg",
        alt: "Visuel de témoignage provisoire",
        width: 720,
        height: 960,
      },
      {
        src: "/placeholders/testimonial-3.svg",
        alt: "Visuel de témoignage provisoire",
        width: 720,
        height: 960,
      },
      {
        src: "/placeholders/testimonial-4.svg",
        alt: "Visuel de témoignage provisoire",
        width: 720,
        height: 960,
      },
    ],
  },
  strongMessage: {
    titleLines: [
      [{ text: "LE CHANGEMENT" }],
      [{ text: "COMMENCE ICI", highlight: true }],
    ],
    paragraphs: [
      [
        { text: "La différence entre ceux qui avancent et les autres ne tient pas au talent." },
      ],
      [
        { text: "Elle tient à une " },
        { text: "méthode claire", emphasis: true },
        { text: ", répétée avec régularité." },
      ],
      [
        { text: "Ce guide te donne les repères pour " },
        { text: "commencer aujourd'hui", emphasis: true },
        { text: ", à ton rythme." },
      ],
    ],
    ctaLabel: "Je commence maintenant",
  },
  faq: {
    title: "Tes questions.",
    items: [
      {
        question: "À qui s'adresse ce guide ?",
        answer:
          "Aux personnes qui veulent avancer avec une méthode simple, sans se disperser entre mille conseils contradictoires.",
      },
      {
        question: "Comment vais-je recevoir mon ebook ?",
        answer:
          "Après validation du paiement, tu reçois un email avec un lien de téléchargement sécurisé et personnel.",
      },
      {
        question: "Puis-je le lire sur mon téléphone ?",
        answer:
          "Oui. Le fichier est au format PDF et se lit sur téléphone, tablette ou ordinateur.",
      },
      {
        question: "Le paiement est-il sécurisé ?",
        answer:
          "Le paiement est traité par notre prestataire de paiement. Tu ne partages jamais tes informations bancaires sur ce site.",
      },
      {
        question: "Et si le contenu ne me convient pas ?",
        answer:
          "La garantie indiquée sur cette page s'applique. Contacte-nous dans le délai prévu pour demander un remboursement.",
      },
    ],
  },
  footer: {
    links: [
      { label: "Mentions légales", href: "/mentions-legales" },
      { label: "CGV", href: "/cgv" },
    ],
  },
  legal: {
    mentions: {
      title: "Mentions légales",
      paragraphs: [
        "Ce contenu est provisoire et sera remplacé par les informations légales de l'éditeur.",
        "Éditeur, hébergeur et coordonnées de contact seront ajoutés ici.",
      ],
    },
    cgv: {
      title: "Conditions générales de vente",
      paragraphs: [
        "Ce contenu est provisoire et sera remplacé par les conditions générales de vente définitives.",
        "Les modalités de paiement, de livraison numérique, de remboursement et de rétractation seront précisées ici.",
      ],
    },
  },
};
