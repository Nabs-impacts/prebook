export interface TextRun {
  text: string;
  emphasis?: boolean;
  icon?: "scale";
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
  followersLabel?: string;
}

export interface LandingProduct {
  name: string;
  highlightWords: string[];
  brandMark: string;
}

export interface LandingBullet {
  icon: "target" | "brain" | "zap";
  label: string;
}

export interface LandingHero {
  titleLines: TitleLine[];
  subtitleLines: string[];
  bullets: LandingBullet[];
  ctaLabel: string;
  freeCtaLabel: string;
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
  icon: "map" | "flask";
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
  freePriceLabel: string;
  freePriceLines: string[];
  freeCtaLabel: string;
  freeUrgency: string;
}

export interface LandingCheckout {
  title: string;
  description: string;
  nameLabel: string;
  namePlaceholder: string;
  emailLabel: string;
  emailPlaceholder: string;
  phoneLabel: string;
  phonePlaceholder: string;
  submitTemplate: string;
  submittingLabel: string;
  validationError: string;
  phoneValidationError: string;
  genericError: string;
  closeLabel: string;
  secureNote: string;
  freeTitle: string;
  freeDescription: string;
  freeSubmitLabel: string;
  freeSubmittingLabel: string;
  freeValidationError: string;
  freeSecureNote: string;
  freeSuccessMessage: string;
  freeDuplicateMessageTemplate: string;
  freePriceLabel: string;
  promoLabel: string;
  promoPlaceholder: string;
  promoApplyLabel: string;
  promoApplyingLabel: string;
  promoRemoveLabel: string;
  promoAppliedLabel: string;
  promoOriginalLabel: string;
  promoDiscountLabel: string;
  promoTotalLabel: string;
  promoError: string;
}

export interface LandingTestimonial {
  src?: string;
  alt: string;
  width?: number;
  height?: number;
  videoUrl?: string;
  author?: string;
  location?: string;
  initials?: string;
  avatarColor?: string;
  rating?: number;
  date?: string;
  paragraphs?: string[];
}

export interface LandingSocialProof {
  title: string;
  countCaptionLines: string[];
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
  freeCtaLabel: string;
}

export interface LandingFaqItem {
  question: string;
  answer: string;
  paragraphs?: TextRun[][];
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
    name: "Amoumoune LN",
    avatarUrl: "/placeholders/Amoumoune-ln-avatar.webp",
    verified: false,
  },
  product: {
    name: "PLUS JAMAIS PERDU",
    highlightWords: ["PLUS JAMAIS PERDU"],
    brandMark: "PJ",
  },
  hero: {
    titleLines: [
      [{ text: "TU VIS UNE VIE QUE" }],
      [{ text: "TU" }, { text: "N'AIMES PAS", highlight: true }, { text: "," }],
      [{ text: "TU NE SAIS PAS" }],
      [{ text: "QUOI FAIRE ?", highlight: true }],
    ],
    subtitleLines: [
      "Et si je te disais qu'il n'est pas trop tard et qu'avec,",
      "1 heure de ton temps et 35 pages tu peux changer ta vie.",
    ],
    bullets: [
      { icon: "target", label: "Un seul livre" },
      { icon: "brain", label: "Droit au but" },
      { icon: "zap", label: "simple a appliquer" },
    ],
    ctaLabel: "APPRENDS A VIVRE MAINTENANT",
    freeCtaLabel: "Recevoir mon guide gratuitement",
  },
  path: {
    titleBefore: "Dans",
    titleAfter: ", tu sauras :",
    steps: [
      {
        title: "Reprendre ta vie en mains.",
        value: "25 000 FCFA",
      },
      {
        title: "Comment tisser les meilleurs liens.",
        value: "15 000 FCFA",
      },
      {
        title: "Apprendre a gérer ton temps.",
        value: "10 000 FCFA",
      },
      {
        title: "Comprendre pourquoi tu abandonnes.",
        value: "20 000 FCFA",
      },
      {
        title: "Choisir sa famille.",
        value: "10 000 FCFA",
      },
    ],
  },
  bonuses: {
    title: "Tu reçois aussi",
    items: [
      {
        icon: "map",
        title: "Un plan d’action",
        description: [
          { text: "Un plan clair pour reprendre ta vie en main " },
          { text: "en 30 jours.", emphasis: true },
        ],
        value: "20 000 FCFA",
      },
      {
        icon: "flask",
        title: "Le protocole",
        description: [
          { text: "Des methodes, des strategies et des raccourcis qui te permettront d'" },
          { text: "eclater tes barrieres morales.", emphasis: true },
        ],
        value: "30 000 FCFA",
      },
    ],
  },
  pricing: {
    valueTotalLabel: "Valeur totale",
    valueTotal: "130 000 FCFA",
    priceLabel: "Ton prix",
    priceLines: ["Accès à vie", "Paiement unique"],
    ctaLabel: "Tout commence ici",
    guarantee: "Remboursé sous 7 jours",
    urgencyTemplate: "Obtiens ton accès à {price}",
    disclaimer: "Le prix actuel ne sera pas maintenu indéfiniment.",
    paymentsDisabled: "Les paiements sont temporairement désactivés.",
    freePriceLabel: "Gratuit",
    freePriceLines: ["Accès à vie", "Sans paiement"],
    freeCtaLabel: "Recevoir gratuitement",
    freeUrgency: "Reçois ton accès gratuitement",
  },
  checkout: {
    title: "Reçois ton accès",
    description:
      "Renseigne ton nom, ton email et ton numéro de téléphone pour recevoir ton guide personnalisé juste après le paiement.",
    nameLabel: "Nom complet",
    namePlaceholder: "Ton nom",
    emailLabel: "Adresse email",
    emailPlaceholder: "toi@exemple.com",
    phoneLabel: "Numéro de téléphone",
    phonePlaceholder: "+227 90 12 34 56",
    submitTemplate: "Payer {price}",
    submittingLabel: "Redirection en cours...",
    validationError: "Veuillez renseigner votre nom, votre email et votre téléphone.",
    phoneValidationError:
      "Numéro de téléphone invalide : format attendu +227 suivi de 8 chiffres.",
    genericError: "Impossible de créer la commande pour le moment.",
    closeLabel: "Fermer",
    secureNote:
      "Paiement sécurisé. Ton lien de téléchargement personnel est envoyé par email.",
    freeTitle: "Reçois ton guide gratuitement",
    freeDescription:
      "Renseigne ton nom et ton email pour recevoir ton guide personnalisé tout de suite.",
    freeSubmitLabel: "Recevoir mon guide gratuitement",
    freeSubmittingLabel: "Envoi en cours...",
    freeValidationError: "Veuillez renseigner votre nom et votre email.",
    freeSecureNote:
      "Aucun paiement demandé. Ton lien de téléchargement personnel est envoyé par email.",
    freeSuccessMessage: "Ton guide arrive par email",
    freeDuplicateMessageTemplate: "Ton guide t’a déjà été envoyé à {email}.",
    freePriceLabel: "Gratuit",
    promoLabel: "Code promo",
    promoPlaceholder: "Ton code promo",
    promoApplyLabel: "Appliquer",
    promoApplyingLabel: "Vérification...",
    promoRemoveLabel: "Retirer",
    promoAppliedLabel: "Code promo appliqué",
    promoOriginalLabel: "Prix initial",
    promoDiscountLabel: "Réduction",
    promoTotalLabel: "Total",
    promoError: "Impossible de vérifier ce code promo.",
  },
  socialProof: {
    title: "Ils ne sont plus perdus",
    countCaptionLines: ["personnes aidées à avancer", "vers leur voie."],
    countCaption: "Personnes aidées.",
    previousLabel: "Avis précédent",
    nextLabel: "Avis suivant",
    slideLabelTemplate: "Témoignage {index} sur {total}",
    dotLabelTemplate: "Aller au témoignage {index}",
    testimonials: [
      {
        alt: "Avis de Mohamed Ali",
        author: "Mohamed Ali",
        location: "Niamey",
        initials: "MA",
        avatarColor: "#0f172a",
        rating: 5,
        date: "17 déc. 2026",
        paragraphs: [
          "Franchement au début j’hésitais à payer pour un guide en ligne, je pensais tomber sur un vieux PDF copié-collé. Au final je l’ai fini le même soir.",
          "Juste Banger le meilleur truc que j'ai lu de ma vie Big up",
        ],
      },
      {
        alt: "Avis d’Aboubacar Kimba",
        author: "Aboubacar Kimba",
        location: "Niamey",
        initials: "AK",
        avatarColor: "#0050c8",
        rating: 4,
        date: "12 déc. 2026",
        paragraphs: [
          "Ebook de Malade GG Amoumoune",
          "Je mets 4 étoiles juste parce que t'es un tocard haha",
        ],
      },
      {
        alt: "Avis d’Abdoul Razak",
        author: "Abdoul Razak",
        location: "Niamey",
        initials: "AR",
        avatarColor: "#166534",
        rating: 5,
        date: "4 déc. 2026",
        paragraphs: [
          "Je suis pas trop du genre à lire des ebooks de dev perso, normalement je décroche au bout de 10 pages. Là c’est passé tout seul parce que ça va droit au but.",
          "Ca passe tout seul sans avoir à me forcer bon travail.",
        ],
      },
      {
        alt: "Avis Anonyme",
        author: "Anonyme",
        location: "Sydney,Etats-Unis",
        initials: "AN",
        avatarColor: "#7c2d12",
        rating: 5,
        date: "26 nov. 2026",
        paragraphs: [
          "J’ai acheté parce que je savais plus quelle direction donner a ma vie. Le guide m’a pas donné une réponse toute faite hein, mais il m’a aidé à poser les vraies questions sur papier.",
          "Aujourd’hui tout n'est pas parfait mais ca va deja mieux merci Ammoumoune",
        ],
      },
      {
        alt: "Avis Anonyme.",
        author: "Anonyme",
        location: "Niamey",
        initials: "AN",
        avatarColor: "#4c1d95",
        rating: 4,
        date: "18 nov. 2026",
        paragraphs: [
          "J’ai failli regretter le premier jour parce que je le trouvais rapide à lire. Puis j’ai refait les exos sérieusement avec un carnet le dimanche d’après.",
          "Là j’ai compris pourquoi c’est pas long pour rien. Utile quand tu tournes en rond et que tout le monde autour te donne 10 avis différents.",
        ],
      },
    ],
  },
  strongMessage: {
    titleLines: [
      [{ text: "Oublie tout ce" }],
      [{ text: "que tu connais !", highlight: true }],
    ],
    paragraphs: [
      [
        { text: "Aujourd'hui dans nos sociétés, " },
        { text: "il est très difficile pour quelqu'un, au vu de son éducation, de vivre sa vie comme il le souhaite..", emphasis: true },
      ],
      [
        { text: "On fait face à " },
        { text: "des préjugés, de la stigmatisation", emphasis: true },
        { text: " et par dessus tout une pression incroyable pour suivre un parcours déjà tracé par des gens qui sont " },
        { text: "inconscients des nouvelles réalités.", emphasis: true },
      ],
      [
        { text: "Tu as le choix :", emphasis: true, icon: "scale" },
        {
          text: " te forcer dans une voie qui n’est pas la tienne, ou la choisir correctement et ",
        },
        { text: "être discipliné sans même le vouloir.", emphasis: true },
      ],
    ],
    ctaLabel: "APPRENDS A VIVRE MAINTENANT",
    freeCtaLabel: "Recevoir mon guide gratuitement",
  },
  faq: {
    title: "Tes questions.",
    items: [
      {
        question: "Et si je veux un remboursement ?",
        answer:
          "Si tu as besoin d'un remboursement tu peux le demander par whatsapp +227 82 19 86 85 et notre equipe examinera la demande.",
      },
      {
        question: "Où est l’arnaque ?",
        answer:
          "Y’en a pas. Le guide découpe la question « Que faire de ma vie ? » en étapes simples et concrètes.",
        paragraphs: [
          [{ text: "Y’en a pas, et je t’explique pourquoi." }],
          [
            { text: "Comment ça marche :", emphasis: true },
            {
              text: " en 1 heure de lecture claire, tu comprends comment trouver ta voie, puis tu passes à l’action avec un plan d’action et 6 activités pour tester ce que tu aimes vraiment.",
            },
          ],
          [
            { text: "Pourquoi ça marche :", emphasis: true },
            {
              text: " parce que tu n’as plus à deviner. « Que faire de ma vie ? » est une question trop grande. Le guide la découpe en étapes : tu identifies ce qui te correspond, tu reconnais la bonne voie à ce que tu ressens, et tu avances avec un plan concret.",
            },
          ],
          [
            {
              text: "Et si après ces étapes il te manque encore des repères, les 6 activités arrivent : tu testes, tu gardes ce qui te donne envie de continuer, tu laisses tomber le reste.",
            },
          ],
          [
            {
              text: "Il n’y a rien de magique là-dedans : uniquement des principes simples et vérifiables dès que tu les appliques.",
            },
          ],
        ],
      },
      {
        question: "Je paie une seule fois ?",
        answer:
          "Oui. Paiement unique, pas d’abonnement. Tu gardes ton ebook à vie.",
      },
      {
        question: "Comment on y a accès ?",
        answer:
          "Juste après ton paiement, tu reçois un email avec ton lien personnel pour télécharger ton guide PDF immédiatement.",
      },
      {
        question: "C’est quel format ?",
        answer:
          "C'est un pdf ma couille!!!!",
      },
    ],
  },
  footer: {
    links: [
      { label: "Retrouver mon lien", href: "/downloads/resend" },
      { label: "Mentions légales", href: "/mentions-legales" },
      { label: "CGV", href: "/cgv" },
    ],
  },
  legal: {
    mentions: {
      title: "Mentions légales",
      paragraphs: [
        "Ce contenu est provisoire et sera remplacé par les informations légales de l’éditeur.",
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
