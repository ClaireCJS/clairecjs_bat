# Casclairedia Code

Casclairedia Code is a monospaced font for terminals and code editors. It’s a small fork of Microsoft’s [Cascadia Code 2102.25](https://github.com/microsoft/cascadia-code/releases/tag/v2102.25) for people who like programming ligatures but don’t want the middle asterisk in `***` to jump up.

- `**` and `***` display as separate, level asterisks.
- Other programming ligatures, including `->`, `=>`, and `*/`, still work.
- In apps that synthesize italics, italic text can look more slanted and be easier to spot. The exact slant depends on the app.
- This build contains the upright variable TrueType font. It does not bundle a separate italic face, Nerd Font icons, or a color emoji font.

## Download and install

1. Download [CasclairediaCode-2102.025.2.ttf](CasclairediaCode-2102.025.2.ttf). On GitHub, open the file and click **Download raw file**.
2. On Windows, right-click the downloaded TTF and select **Install**. On other systems, use your system’s font installer.
3. Select **Casclairedia Code** as the font face in your editor or terminal. In Windows Terminal, open **Settings**, select your profile, and go to **Appearance → Font face**.

If the font doesn’t appear in the picker right away, reopen the app. Leave ligatures enabled if you want the remaining programming ligatures.

### Try it

Paste this into your editor or terminal. GitHub’s preview uses its own font, so the difference is only visible in an app using Casclairedia Code.

```text
*  **  ***  ****
a -> b    x => y    /* comment */
```

## Build from upstream

Download the [official Cascadia Code 2102.25 release](https://github.com/microsoft/cascadia-code/releases/tag/v2102.25) and extract `ttf/CascadiaCode.ttf`. From this project folder, run:

```sh
python -m pip install fonttools==4.63.0 uharfbuzz==0.56.0
python build_font.py path/to/ttf/CascadiaCode.ttf CasclairediaCode-test.ttf
```

The [build script](build_font.py) removes the asterisk substitution, renames the font family, and uses HarfBuzz to verify that repeated stars stay level and several unrelated ligatures are unchanged. It refuses to overwrite an existing output file.

See the [release notes](CHANGELOG.md) for version history.

## License and credits

Casclairedia Code is distributed under the [SIL Open Font License 1.1](OFL.txt). The upstream font is copyright Microsoft Corporation. “Cascadia Code” is Microsoft’s Reserved Font Name; Casclairedia Code is an independent derivative, not an official Microsoft release.
