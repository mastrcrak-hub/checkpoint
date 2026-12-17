# CHECKPOINT

Medio independiente en español para seguir publicaciones de **Xbox Wire**, **PlayStation Blog Latinoamérica**, **Nintendo México** y el canal oficial de **Steam**. No está afiliado a las marcas. Los titulares se muestran en su idioma original y enlazan a la publicación original. No republica artículos ni imágenes de terceros.

- [Sitio](https://mastrcrak-hub.github.io/checkpoint/)
- [Sitemap](https://mastrcrak-hub.github.io/checkpoint/sitemap.xml)
- [Estado de las fuentes](https://mastrcrak-hub.github.io/checkpoint/status.json)

El workflow consulta dos veces por hora, a los minutos 07 y 37 UTC. GitHub Actions puede retrasar ejecuciones programadas. No necesita claves ni dependencias de pago. Cuando las fuentes no responden, se conserva la última publicación. Se verifican dominios, rutas y fechas; se eliminan duplicados por URL normalizada y por titular normalizado dentro de plataforma y fecha.

Para probar: `python3 build.py`, seguido de `python3 -m http.server 8000 -d _site`. Para desplegar: Pages → Source → GitHub Actions. El archivo `google-verification.txt` solo debe contener el valor de la etiqueta de propiedad de Search Console.
