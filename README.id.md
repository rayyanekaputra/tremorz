# tremorz

*[english »](README.md)*

proof-of-concept obfuscator python yang **bikin script gampang dibaca jadi
susah dibaca, tapi jalannya tetap sama persis**.

dia jalanin transform ast yang menjaga semantik (anggap aja kayak minifier)
plus pass penyembunyi literal dan pelapisan, jadi script `hello world` yang
sepele pun berubah jadi sesuatu yang males dibaca orang. runtime-nya
**cuma pakai stdlib** — nggak ada dependency yang ikut ke file hasilnya.

![demo overview tremorz](tapes/overview.gif)

> ⚠ poc ini **cuma bikin kode susah dibaca doang**. ini bukan anti-tamper dan
> bukan anti-debug — begitu di-debug, semuanya ketahuan lagi. satu-satunya yang
> dihalangin cuma manusia yang sekilas baca file-nya. stdout sama, exit code
> sama, cuma bikin males dibaca.

## ngapain aja

- buang docstring sama komentar, rename nama-nama lokal
- encode string literal jadi byte dan lewatin panggilan builtin via `getattr`
- tulis ulang angka jadi aritmetika, boolean jadi perbandingan, pecah string
- ubah import jadi `__import__`, suntik kode mati (dead code)
- bisa lipat seluruh program jadi satu baris `exec(compile(...))` yang buram

tiap transform itu pass yang berdiri sendiri di atas ast, dan hasilnya dicek
biar menghasilkan **stdout dan exit code yang identik** sama aslinya.

## instalasi

butuh python 3.12+ dan [uv](https://docs.astral.sh/uv/).

```sh
git clone <repo url> tremorz
cd tremorz
uv sync
```

![demo instalasi](tapes/install.gif)

## mulai cepat

```sh
uv run tremorz examples/demo.py -o out.py            # level 1
uv run python out.py                                 # tetap jalan sama aja
```

![demo mulai cepat](tapes/quickstart.gif)

file input nggak pernah diutak-atik; kode hasil obfuscate ditulis ke `-o`.

## level

pilih seberapa keras obfuscate-nya pakai `--level 1..10`. tiap level nambahin
satu pass di atas level-level di bawahnya; level 1–3 tetap pakai semantik poc
aslinya.

![demo level](tapes/levels.gif)

| level | nambahin    | apa yang dilakuin pass-nya                            |
|-------|-------------|-------------------------------------------------------|
| `1`   | minify + mangle | buang docstring/komentar, rename nama lokal       |
| `2`   | strings     | encode string literal jadi byte, builtin lewat getattr |
| `3`   | exec layer  | bungkus seluruh program jadi satu baris `exec/compile` |
| `4`   | numbers     | tulis ulang int literal jadi aritmetika `xor`         |
| `5`   | booleans    | sembunyiin `True`/`False` jadi perbandingan (`1==1`)  |
| `6`   | junk        | suntik satu variabel lokal mati per fungsi            |
| `7`   | imports     | ubah `import x` jadi assignment `__import__`           |
| `8`   | strsplit    | pecah string literal jadi gabungan per-karakter        |
| `9`   | branches    | suntik satu cabang yang nggak akan kejalan per fungsi  |
| `10`  | double exec | bungkus lagi satu lapis `exec/compile` di atas level 3 |

> catatan: pembungkusan exec aktif di tiap level ≥ 3, jadi level 4–9 juga keluar
> sebagai satu baris buram yang di dalamnya bawa pass-pass tambahannya.

## tema nama

buat seru-seruan, `--function-names` milih kosakata buat nama lokal yang
di-mangle. default-nya ngebosenin (`_t1`, `_t2`); temanya nggak.

![demo tema](tapes/themes.gif)

| tema      | nama hasil mangle jadinya |
|-----------|---------------------------|
| `default` | `_t1`, `_t2`, `_t3`, ...   |
| `food`    | `apple`, `bagel`, `caper`, ... |
| `dogs`    | `corgi`, `pug`, `husky`, ... |

```sh
uv run tremorz examples/demo.py -o out.py --function-names dogs
# def greet(corgi, pug=3):
#     for beagle in range(pug): ...
```

ini murni kosmetik — temanya cuma ngubah *nama* yang dibikin, bukan nama mana
yang boleh di-rename atau aturan kebenaran apa pun.

## menu bantuan

`--help` udah berwarna (ngehargain `NO_COLOR` / `FORCE_COLOR` / `--no-color`)
dan jelasin tiap level sama tema.

![demo bantuan](tapes/help.gif)

## kebenaran (correctness)

inti dari semuanya: hasilnya harus tetap jalan. `src/tremorz/verify.py` jalanin
file asli sama file hasil obfuscate bareng-bareng terus bandingin stdout +
exit code.

![demo verifikasi](tapes/verify.gif)

> dia ngecek perilaku, bukan struktur — verify yang hijau artinya "nggak keliatan
> rusak", bukan "sama persis byte-per-byte". traceback sama nomor baris masih
> bisa geser di level-level yang dibungkus exec.

## flag

| flag                     | fungsinya                                             |
|--------------------------|------------------------------------------------------|
| `input`                  | file `.py` sumber yang mau diobfuscate                |
| `-o`, `--output FILE`    | tempat nulis `.py` hasilnya (wajib)                   |
| `--level 1..10`          | seberapa keras obfuscate-nya (default `1`)            |
| `--function-names THEME` | kosakata nama mangle: `default`, `food`, `dogs`       |
| `--no-color`             | matiin warna di bantuan/output                        |
| `-h`, `--help`           | tampilin menu bantuan                                 |

## pengembangan

```sh
uv run pytest -q
```

matriks test-nya jalanin tiap script contoh di tiap level, jadi pass yang rusak
bakal keliatan sebagai verifikasi yang gagal.

![demo pengembangan](tapes/development.gif)

catatan buat kontributor ada di [agents.md](AGENTS.md) sama
[claude.md](CLAUDE.md). gif demonya digenerate dari file `.tape` di
[tapes/](tapes) pakai [vhs](https://github.com/charmbracelet/vhs):

```sh
vhs tapes/overview.tape      # generate ulang satu
for t in tapes/*.tape; do vhs "$t"; done   # semuanya
```

## di luar cakupan

opaque predicate, control-flow flattening, anti-tamper, output `.pyc`/biner,
dan performa kode hasil obfuscate. ini poc, bukan produk.
