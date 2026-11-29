// Cambia estos datos por los tuyos.
export const sitio = {
  nombre: 'Gibran Cortes',
  lema: 'Fotografía de Danza, Retrato y Alimentos',
};

// El "slug" debe coincidir con la carpeta en src/assets/fotos/
export const secciones = [
  { slug: 'danza', titulo: 'Danza' },
  { slug: 'retrato', titulo: 'Retrato' },
  { slug: 'comercial-alimentos', titulo: 'Comercial · Alimentos' },
];

// Datos de contacto: única fuente para la página /contacto/.
export const contacto = {
  // Solo dígitos, con código de país (52 = México), sin "+" ni espacios.
  whatsapp: '523122720927',
  mensajeWhatsapp: 'Hola Gibran, vi tu portafolio y me interesa una sesión.',
  instagram: 'gibranc.photo',
  correo: 'gibrancortesphoto@gmail.com',
  asuntoCorreo: 'Contacto desde el portafolio',
};

// Si un dato tiene mal formato, el build falla aquí y no en producción.
if (!/^\d{11,15}$/.test(contacto.whatsapp)) {
  throw new Error(`contacto.whatsapp debe tener solo dígitos con código de país: "${contacto.whatsapp}"`);
}
if (!/^[a-z0-9._]{1,30}$/i.test(contacto.instagram)) {
  throw new Error(`contacto.instagram debe ser solo el usuario: "${contacto.instagram}"`);
}
if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(contacto.correo)) {
  throw new Error(`contacto.correo no tiene formato válido: "${contacto.correo}"`);
}

// "+52 312 272 0927": código de país y número nacional de 10 dígitos.
const n = contacto.whatsapp;
const telefonoVisible = `+${n.slice(0, -10)} ${n.slice(-10, -7)} ${n.slice(-7, -4)} ${n.slice(-4)}`;

export const enlacesContacto = [
  {
    red: 'whatsapp',
    nombre: 'WhatsApp',
    detalle: telefonoVisible,
    href: `https://wa.me/${contacto.whatsapp}?text=${encodeURIComponent(contacto.mensajeWhatsapp)}`,
  },
  {
    red: 'instagram',
    nombre: 'Instagram',
    detalle: `@${contacto.instagram}`,
    href: `https://www.instagram.com/${contacto.instagram}/`,
  },
  {
    red: 'gmail',
    nombre: 'Correo',
    detalle: contacto.correo,
    href: `mailto:${contacto.correo}?subject=${encodeURIComponent(contacto.asuntoCorreo)}`,
  },
] as const;
