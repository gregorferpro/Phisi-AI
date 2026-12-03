// DATOS DE DEMOSTRACIÓN SINTÉTICOS (copia de backend/data/demo/demo_emails.json).
// Sirven solo para rellenar el formulario durante la demostración; el resultado que se
// muestra es siempre la predicción real del modelo.
export const DEMO_EMAILS = {
  sospechoso: {
    label: 'Ejemplo sospechoso',
    sender: 'security-alert@paypa1-support.com',
    subject: 'Urgent: Your account has been suspended',
    body:
      'Dear Customer,\n\nWe detected unusual activity on your account and it has been temporarily suspended. ' +
      'To restore access, you must verify your identity within 24 hours.\n\n' +
      'Click here to confirm your billing information: http://paypa1-verify-account.com/login\n\n' +
      'If you do not verify your account, it will be permanently closed.\n\nThank you,\nAccount Security Team',
  },
  legitimo: {
    label: 'Ejemplo legítimo',
    sender: 'maria.lopez@university.edu',
    subject: 'Project meeting moved to Thursday',
    body:
      'Hi team,\n\nThe AI project meeting has been moved to Thursday at 10:00 in room B-204. ' +
      'Please bring the updated slides and the results of the model evaluation so we can review them ' +
      'before the presentation.\n\nLet me know if you cannot attend.\n\nBest regards,\nMaria',
  },
}

export const toRawEmail = ({ sender, subject, body }) =>
  `From: ${sender}\nTo: you@example.com\nSubject: ${subject}\nContent-Type: text/plain; charset=utf-8\n\n${body}`
