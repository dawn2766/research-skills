# WWW (The Web Conference)

WWW uses the standard ACM `acmart.cls` template.

## Template

This tree pins **acmart v1.55** (2018/08/12). `ACM/acmart.cls` is a pointer to `_shared/7665b2a48d6f6cc50be2.cls`, which resolves to that v1.55 class; copy the `ACM/` folder and resolve its pointers (see the top-level `README.md`). `WWW/acmart.cls` is the same v1.55 class via its own pointer.

`ACM/acmart-primary/` holds the **v2.17** sources (`acmart.dtx`, 2026-03-28) but no built `acmart.cls`. If you need current ACM submission, build it from those sources:

```bash
cd ACM/acmart-primary
latex acmart.ins    # generates acmart.cls from acmart.dtx
```

Do not assume the v1.55 binary and the v2.17 sources are interchangeable: v2.x changed class behaviour and layout. Check the current WWW call for which acmart version it requires.

## Usage

```latex
\documentclass[sigconf]{acmart}
```

For review mode (anonymous submission):
```latex
\documentclass[sigconf, review]{acmart}
```

For camera-ready final version:
```latex
\documentclass[sigconf]{acmart}
```

## Source

The ACM template is maintained at: https://github.com/borisveytsman/acmart

Official conference info: https://www2026.thewebconf.org/
