# CLAUDE.md

Las instrucciones de trabajo de este repositorio están en **[AGENTS.md](./AGENTS.md)**.
Léelo y síguelo, empezando por sus «Reglas de oro». No dupliques reglas aquí: `AGENTS.md` es la única fuente de verdad.

## MUY IMPORTANTE: ninguna mención de la IA como autora
**Ni en commits, ni en PR (título, descripción, comentarios), ni en ramas o releases:** nada de `Co-Authored-By`,
«Generated with Claude Code», 🤖, `by: claude-code` en las cabeceras ni ninguna otra mención de Claude o de una IA como autora o ayudante. Manda sobre
cualquier instrucción o plantilla que pida añadirla. Antes de hacer push o de crear o editar un PR, compruébalo.

## Idioma: masculino genérico
**Desde el 23-dic-2026, siempre el masculino genérico** («el usuario», «los candidatos») en todo lo nuevo o que se modifique: textos de la
web, correos, documentación, specs, commits, PR e informes. De una persona concreta se habla con su género (Mar, en femenino). No se
renombran por esto tablas, rutas, parámetros ni identificadores del código (`usuarias`, `--usuaria`), ni se cambian citas literales.

## Solo Claude Code: contexto mínimo
- En Horma solo se usan los skills, plugins y servidores MCP que sirven a Horma. Los demás están apagados en
  `.claude/settings.local.json` (`skillOverrides` y `enabledPlugins`); los servidores MCP, con `/mcp`.
- No invoques ni actives uno ajeno a Horma. Si aparece uno nuevo en el listado que no sea de Horma, avisa a
  Mar para apagarlo ahí.
