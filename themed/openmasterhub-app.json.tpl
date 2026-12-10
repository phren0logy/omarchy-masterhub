{
  "schemaVersion": 1,
  "id": "omarchy",
  "name": "Omarchy",
  "author": "omarchy-masterhub",
  "description": "The current Omarchy theme; follows every theme switch.",
  "appearance": "{{ mode }}",
  "inherits": "{{ mode }}",
  "followsSystem": false,
  "tokens": {
    "color": {
      "canvas": "{{ darker_background }}",
      "sunken": "{{ dark_background }}",
      "bg": "{{ background }}",
      "surface": "{{ mix background lighter_background 50% }}",
      "raised": "{{ lighter_background }}",
      "dialog": "{{ lighter_background }}",
      "rail": "{{ background }}",
      "chip": "{{ lighter_background }}",
      "canvasDot": "{{ mix darker_background foreground 8% }}",
      "border": "{{ mix background foreground 14% }}",
      "border2": "{{ mix background foreground 24% }}",
      "text1": "{{ foreground }}",
      "text2": "{{ mix background foreground 72% }}",
      "text3": "{{ mix background foreground 55% }}",
      "accent": "{{ accent }}",
      "accentFill": "{{ accent }}",
      "onAccent": "{{ background }}",
      "focus": "{{ accent }}",
      "selection": "{{ selection }}",
      "success": "{{ green }}",
      "warning": "{{ yellow }}",
      "danger": "{{ red }}",
      "onDanger": "{{ background }}",
      "claim": "{{ yellow }}"
    }
  }
}
