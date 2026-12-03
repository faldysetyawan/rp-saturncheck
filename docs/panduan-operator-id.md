# Panduan Operator rp-saturncheck (Bahasa Indonesia)

Panduan ini menjelaskan cara memakai **rp-saturncheck** untuk memeriksa
kesiapan node Rocket Pool dan membaca kondisi likuiditas rETH. Semua
contoh perintah di panduan ini sudah dijalankan dan terverifikasi
terhadap kode di repo ini; contoh output dikutip dari file di folder
`samples/` atau dari fixture di folder `fixtures/`.

> Catatan bahasa: laporan yang dihasilkan alat ini (JSON, Markdown,
> HTML, CSV) ditulis dalam Bahasa Inggris. Panduan ini menerjemahkan
> dan menjelaskan arti setiap bagian laporan tersebut.

## Daftar isi

1. [Pengantar](#1-pengantar)
2. [Prasyarat](#2-prasyarat)
3. [Instalasi](#3-instalasi)
4. [Perintah `readiness`: laporan kesiapan node](#4-perintah-readiness-laporan-kesiapan-node)
5. [Membaca temuan (findings) laporan readiness](#5-membaca-temuan-findings-laporan-readiness)
6. [Perintah `liquidity`: snapshot likuiditas rETH](#6-perintah-liquidity-snapshot-likuiditas-reth)
7. [Membaca temuan snapshot liquidity](#7-membaca-temuan-snapshot-liquidity)
8. [Mode fixture dan reproduksi offline](#8-mode-fixture-dan-reproduksi-offline)
9. [Troubleshooting](#9-troubleshooting)
10. [Konteks upgrade Saturn](#10-konteks-upgrade-saturn)
11. [Glosarium](#11-glosarium)
12. [FAQ](#12-faq)

## 1. Pengantar

`rp-saturncheck` adalah alat baris perintah (CLI) untuk membuat dua
jenis laporan Rocket Pool:

- **`readiness`** — laporan kesiapan satu node operator: status
  registrasi, minipool legacy, megapool dan validatornya, stake RPL,
  bond ETH, tiket antrean ekspres, dan temuan (findings) berbahasa
  sederhana tentang hal-hal yang perlu perhatian operator.
- **`liquidity`** — snapshot kondisi likuiditas rETH pada satu blok:
  deposit pool, exchange rate rETH, kolateral penebusan (redemption
  collateral), antrean validator, dan turunan seperti kapasitas burn
  maksimum.

Sifat utama alat ini:

- **Read-only.** Alat ini hanya membaca keadaan publik protokol lewat
  `eth_call`, `eth_blockNumber`, dan `eth_getBalance`. Tidak ada
  kunci privat, tidak ada penandatanganan, tidak ada transaksi.
  Menjalankannya tidak mengubah apa pun di chain dan tidak berisiko
  terhadap dana.
- **Satu blok terpaku (pinned block).** Semua nilai dalam satu laporan
  dibaca pada nomor blok yang sama, sehingga laporan bisa
  direproduksi persis dan dicek ulang terhadap block explorer mana
  pun.
- **Alamat kontrak diselesaikan saat runtime.** Setiap alamat kontrak
  protokol dibaca dari registri RocketStorage pada blok tersebut,
  bukan ditulis tetap di kode. Laporan tetap benar sesudah upgrade
  kontrak protokol.
- **Tanpa dependensi.** Murni Python standard library. Tidak ada
  paket pihak ketiga yang perlu dipasang.
- **Bukan nasihat keuangan.** Snapshot liquidity melaporkan kondisi
  on-chain bertanggal saja. Alat ini tidak mint, tidak redeem, dan
  tidak merekomendasikan transaksi apa pun.

## 2. Prasyarat

- **Python 3.10 atau lebih baru.** Cek dengan `python3 --version`.
- **Git**, untuk mengkloning repo.
- **Koneksi internet** ke endpoint JSON-RPC Ethereum, hanya untuk mode
  live. Mode fixture (Bab 8) berjalan sepenuhnya offline.
- Alamat node yang ingin diperiksa (untuk `readiness`). Alamatnya
  publik; laporan bisa dibuat untuk node siapa pun karena semua data
  yang dibaca adalah data publik on-chain.

Tidak dibutuhkan: wallet, kunci privat, seed phrase, saldo ETH,
maupun akun apa pun. Jangan pernah memasukkan seed phrase atau kunci
privat ke alat ini — alat ini tidak pernah memintanya.

## 3. Instalasi

Kloning repo lalu masuk ke foldernya:

```bash
git clone https://github.com/faldysetyawan/rp-saturncheck
cd rp-saturncheck
```

Ada dua cara menjalankan alat ini:

**Cara A — langsung dari folder repo (tanpa instalasi):**

```bash
python3 -m rp_saturncheck --help
```

**Cara B — pasang sebagai perintah `rp-saturncheck`:**

```bash
pip install .
rp-saturncheck --help
```

Kedua cara menghasilkan keluaran yang sama. Contoh-contoh di panduan
ini memakai Cara A (`python3 -m rp_saturncheck ...`) supaya bisa
langsung dicoba tanpa instalasi.

Output `python3 -m rp_saturncheck --help`:

```text
usage: rp-saturncheck [-h] {readiness,liquidity} ...

Read-only Saturn-era Rocket Pool reports: node readiness and rETH liquidity
snapshots.

positional arguments:
  {readiness,liquidity}
    readiness           Build a node readiness report (JSON + Markdown)
    liquidity           Build an rETH liquidity snapshot (JSON + HTML + CSV +
                        Markdown)

options:
  -h, --help            show this help message and exit
```

Verifikasi instalasi dengan menjalankan test suite (offline, tanpa
jaringan):

```bash
python3 -m unittest discover -s tests
```

Suite yang sehat menampilkan `OK` dengan 29 tes lulus.

## 4. Perintah `readiness`: laporan kesiapan node

### 4.1 Sintaks dan opsi

```text
python3 -m rp_saturncheck readiness <alamat-node> [opsi]
```

| Opsi | Arti |
|---|---|
| `<alamat-node>` | Alamat node operator, format `0x...` (wajib) |
| `--network {mainnet,hoodi}` | Jaringan; default `mainnet` |
| `--rpc <url>` | Endpoint JSON-RPC sendiri (default: endpoint publik bawaan jaringan) |
| `--block <nomor>` | Paksa pembacaan pada nomor blok tertentu (reproduksi laporan lama) |
| `--out <path>` | Tulis laporan JSON ke file (default: tampil di stdout) |
| `--markdown <path>` | Tulis laporan Markdown ke file |
| `--fixture <path>` | Putar ulang fixture terekam, tanpa jaringan (Bab 8) |
| `--record <path>` | Rekam respons RPC live ke file fixture sambil membuat laporan |

Output `--help` lengkapnya:

```text
usage: rp-saturncheck readiness [-h] [--network {hoodi,mainnet}] [--rpc RPC]
                                [--block BLOCK] [--out OUT]
                                [--markdown MARKDOWN] [--fixture FIXTURE]
                                [--record RECORD]
                                node
```

### 4.2 Contoh: demo offline (tanpa jaringan)

Perintah berikut memakai fixture sintetis bawaan repo. Fixture
sintetis berisi nilai karangan untuk keperluan tes (lihat field
`note` di dalam file fixture) — cocok untuk belajar membaca laporan
tanpa menyentuh jaringan:

```bash
python3 -m rp_saturncheck readiness 0x1111111111111111111111111111111111111111 \
  --fixture fixtures/synthetic_mainnet.json \
  --out report.json --markdown report.md
```

Isi `report.md` yang dihasilkan (dikutip utuh dari hasil jalan
perintah di atas; alamat-alamatnya adalah alamat contoh sintetis):

```markdown
# Rocket Pool node readiness report

- Node: `0x1111111111111111111111111111111111111111`
- Network: mainnet
- Block: 26000000
- Generated: 2026-12-03T19:29:43.999916+00:00
- Registered: yes

## Findings

- **info** — 1 minipool(s) in Prelaunch are waiting to be staked by the operator.

## Registration

- Registered at (unix): 1704067200
- Timezone: Asia/Jakarta
- Withdrawal address: `0x5555555555555555555555555555555555555555`
- Average node fee: 0.1400 (fraction of rewards)
- Smoothing pool opted in: yes
- Unclaimed rewards: 0.000000 ETH

## Bond, stake and queue

- ETH bonded: 28.000000 (megapool 12.000000, minipool 16.000000)
- ETH borrowed: 132.000000
- RPL staked: 500.000000 (megapool 300.000000, legacy 200.000000)
- RPL unstaking / locked: 0.000000 / 0.000000
- Collateralisation ratio: 5.7143
- Bond requirement (1 validator): 4.000000 ETH
- Deposit credit: 1.000000 ETH; usable credit+balance: 5.000000 ETH
- Express tickets: 2 (provisioned: yes)

## Minipools (legacy)

- Total 2 · active 2 · staking 1 · finalised 0

| Minipool | Status | Node bond (ETH) | User ETH | Finalised |
|---|---|---:|---:|---|
| `0x2222222222222222222222222222222222222222` | Staking | 8.000000 | 24.000000 | no |
| `0x3333333333333333333333333333333333333333` | Prelaunch | 8.000000 | 24.000000 | no |

## Megapool (Saturn)

- Megapool: `0x4444444444444444444444444444444444444444`
- Validators: 3 total · 2 active · 0 exiting · 0 locked
- Node bond: 12.000000 ETH · user capital: 84.000000 ETH
- Queued bond/capital: 4.000000 / 28.000000 ETH
- Debt: 0.000000 ETH · refund value: 0.000000 ETH · pending rewards: 0.250000 ETH
- New validator bond requirement: 4.000000 ETH
- Delegate expired: no

| ID | Pubkey | Staked | In queue | Exiting | Locked | Dissolved |
|---:|---|---|---|---|---|---|
| 0 | `0x0101010101010101…` | yes | no | no | no | no |
| 1 | `0x0202020202020202…` | yes | no | no | no | no |
| 2 | `0x0303030303030303…` | no | yes | no | no | no |

## Protocol context

- Deposit pool excess balance: 1500.000000 ETH
- Queue lengths: express 12 · standard 340
- rETH exchange rate: 1.150000 ETH per rETH
- rETH total collateral: 400000.000000 ETH · collateral rate: 0.2500
```

(Laporan lengkap juga memuat bagian "What these numbers mean" dan
daftar alamat kontrak hasil resolusi RocketStorage; keduanya dibahas
di bawah.)

### 4.3 Contoh: laporan live untuk node sungguhan

```bash
python3 -m rp_saturncheck readiness <alamat-node> \
  --out report.json --markdown report.md
```

Tanpa `--block`, alat membaca blok terbaru dari RPC lalu memaku
seluruh pembacaan ke blok itu. Contoh nyata dari data mainnet asli
tersedia di repo: `samples/readiness-mainnet-sample.md` (node
`0x732383f65284c683d8707d74589a8cb0d7bfa1ef`, blok 26545178,
direkam 3 Des 2026). Potongan pentingnya:

```markdown
## Findings

- **ok** — No readiness issues detected at this block.

## Bond, stake and queue

- ETH bonded: 8.000000 (megapool 8.000000, minipool 0.000000)
- ETH borrowed: 56.000000
- RPL staked: 0.000000 (megapool 0.000000, legacy 0.000000)
- Collateralisation ratio: 2.0000
- Bond requirement (1 validator): 4.000000 ETH
- Express tickets: 0 (provisioned: yes)

## Megapool (Saturn)

- Megapool: `0x9eb8caab0c0118d58d2e33ce9c1df6f5a2549e2e`
- Validators: 2 total · 2 active · 0 exiting · 0 locked
- Node bond: 0.000000 ETH · user capital: 0.000000 ETH
- Queued bond/capital: 8.000000 / 56.000000 ETH
- Delegate expired: no
```

Cara membaca contoh nyata ini: node tersebut punya 2 validator
megapool yang masih **di antrean** (queued bond 8 ETH = 2 × 4 ETH,
queued capital 56 ETH = 2 × 28 ETH modal pengguna), belum ada
minipool legacy, tidak ada utang megapool, dan tidak ada temuan
masalah. Laporan ini bisa direproduksi persis secara offline:

```bash
python3 -m rp_saturncheck readiness 0x732383f65284c683d8707d74589a8cb0d7bfa1ef \
  --fixture fixtures/mainnet_sample.json --markdown report.md
```

### 4.4 Struktur laporan readiness

Laporan JSON dan Markdown memuat bagian-bagian berikut:

- **Kepala laporan** — alamat node, jaringan, nomor blok, waktu
  pembuatan (UTC), status terdaftar atau tidak.
- **Findings** — daftar temuan terpenting, dibahas di Bab 5. Baca
  bagian ini lebih dulu.
- **Registration** — waktu registrasi (unix), zona waktu node,
  withdrawal address, rata-rata node fee (fraksi reward, mis. 0.1400
  = 14%), status smoothing pool, dan reward yang belum diklaim.
- **Bond, stake and queue** — ETH yang dibonding operator (dipecah
  megapool/minipool), ETH pinjaman dari pengguna (borrowed), RPL yang
  distake (dipecah megapool/legacy) beserta yang sedang unstaking dan
  terkunci, rasio kolateralisasi (collateralisation ratio),
  kebutuhan bond untuk 1 validator yang dibaca langsung dari
  kontrak, deposit credit, dan jumlah tiket antrean ekspres.
- **Minipools (legacy)** — hitungan total/aktif/staking/finalised dan
  tabel per minipool: alamat, status, bond node, ETH pengguna,
  status finalised. Status minipool mengikuti enum protokol:
  `Initialised`, `Prelaunch`, `Staking`, `Withdrawable`,
  `Dissolved`. Daftar dibatasi 64 minipool pertama; bila node punya
  lebih, laporan menandai daftar terpotong (truncated) dan hitungan
  totalnya tetap ditampilkan.
- **Megapool (Saturn)** — alamat megapool, hitungan validator
  (total/aktif/exiting/locked), bond node dan modal pengguna, bond
  dan modal yang masih di antrean, utang (debt), nilai refund,
  reward tertunda (pending rewards), kebutuhan bond validator baru,
  status kedaluwarsa delegate, dan tabel per validator (staked,
  in queue, exiting, locked, dissolved). Daftar dibatasi 128
  validator pertama. Bila node belum punya megapool, bagian ini
  menyatakan megapool belum terdeploy.
- **Protocol context** — konteks protokol pada blok yang sama: excess
  balance deposit pool, panjang antrean ekspres dan standar, exchange
  rate rETH, total kolateral rETH dan collateral rate.
- **What these numbers mean** — penjelasan bahasa sederhana untuk
  bond, stake RPL, tiket ekspres, utang megapool, deposit credit,
  dan konteks protokol, masing-masing dengan tautan ke dokumentasi
  resmi Rocket Pool.
- **Contracts resolved via RocketStorage** — alamat setiap kontrak
  yang dipakai laporan, hasil resolusi dari RocketStorage pada blok
  tersebut. Bagian ini membuat laporan bisa diaudit: pembaca dapat
  memeriksa alamat yang sama di block explorer.

### 4.5 Alamat yang belum terdaftar

Bila alamat yang diperiksa bukan node terdaftar di jaringan itu,
laporan berhenti di temuan kritis:

```text
- **critical** — Address is not a registered Rocket Pool node on this network.
```

Penyebab tersering: salah jaringan (node terdaftar di Hoodi tetapi
diperiksa dengan `--network mainnet`, atau sebaliknya), atau alamat
yang dimasukkan adalah alamat wallet biasa, bukan alamat node.

### 4.6 Jaringan Hoodi (testnet)

```bash
python3 -m rp_saturncheck readiness <alamat-node> --network hoodi \
  --out report.json --markdown report.md
```

Hoodi adalah testnet publik Rocket Pool (chain ID 560048). Endpoint
RPC default Hoodi adalah `https://rpc.hoodi.ethpandaops.io` dan
RocketStorage Hoodi berada di
`0x594Fb75D3dc2DFa0150Ad03F99F97817747dd4E1`. Semua opsi lain bekerja
sama seperti mainnet.

### 4.7 Mereproduksi laporan lama dengan `--block`

```bash
python3 -m rp_saturncheck readiness <alamat-node> --block <nomor-blok>
```

Perintah ini membaca ulang keadaan persis pada blok tersebut. Untuk
blok lama, endpoint RPC harus mampu menjawab `eth_call` historis
(archive node); endpoint publik non-archive umumnya hanya menyimpan
keadaan terkini dan beberapa ribu blok terakhir. Bila RPC menolak
blok lama, gunakan RPC archive sendiri lewat `--rpc`, atau putar
ulang fixture rekamannya (Bab 8).

## 5. Membaca temuan (findings) laporan readiness

Setiap temuan punya tingkat (level): `critical`, `attention`,
`info`, atau `ok`. Tabel berikut menjelaskan setiap temuan yang bisa
muncul, kondisi pemicunya, dan tindak lanjut yang disarankan.
Tindak lanjut dilakukan dengan alat resmi Rocket Pool (Smartnode),
bukan dengan rp-saturncheck — alat ini hanya melaporkan.

| Level | Temuan (teks laporan) | Artinya | Tindak lanjut |
|---|---|---|---|
| critical | "Address is not a registered Rocket Pool node on this network." | Alamat bukan node terdaftar di jaringan yang dipilih. | Periksa jaringan (`--network`) dan alamat node. |
| attention | "Megapool delegate is expired; upgrade the delegate before relying on megapool operations." | Delegate megapool kedaluwarsa; operasi megapool bisa terganggu. | Upgrade delegate megapool lewat Smartnode sebelum mengandalkan operasi megapool. |
| attention | "N megapool validator(s) are locked (exit challenged); review exit status promptly." | Ada validator megapool yang exit-nya ditantang (challenged) sehingga terkunci. | Tinjau status exit validator tersebut segera; validator terkunci tidak menghasilkan reward normal. |
| attention | "Megapool carries debt of X ETH; rewards will service it before distribution." | Megapool menanggung utang (mis. dari penalti); reward dipakai melunasi utang lebih dulu. | Pantau utang menurun dari reward; cari penyebab utang (mis. penalti beacon chain). |
| attention | "Legacy RPL stake is below the minimum for the bonded minipool ETH; legacy rewards may be reduced." | Stake RPL legacy di bawah minimum untuk ETH minipool yang dibonding. Hanya muncul bila node masih membonding minipool legacy. | Tambah stake RPL legacy sampai mencapai minimum yang dilaporkan, atau terima pengurangan reward legacy. |
| info | "N minipool(s) in Prelaunch are waiting to be staked by the operator." | Minipool sudah terdanai dan menunggu operator menjalankannya (stake). | Jalankan perintah stake minipool di Smartnode; minipool Prelaunch belum menghasilkan reward. |
| info | "N minipool(s) are Dissolved; user ETH was returned to the deposit pool." | Minipool dibubarkan; ETH pengguna sudah kembali ke deposit pool. | Tidak ada tindakan wajib; catat untuk pembukuan. |
| info | "Node runs legacy minipools only; no megapool deployed yet. New validators in the Saturn era use megapools (4 ETH bond)." | Node hanya menjalankan minipool legacy; megapool belum terdeploy. | Validator baru dibuat lewat megapool (bond 4 ETH); deploy megapool bila ingin menambah validator. |
| info | "No express-queue tickets remain; new megapool validators will use the standard queue." | Tiket antrean ekspres habis. | Validator megapool baru menunggu di antrean standar; waktu tunggu bergantung permintaan modal. |
| info | "Unclaimed rewards of X ETH are waiting in the node manager." | Ada reward yang belum diklaim. | Klaim reward lewat Smartnode bila diinginkan. |
| ok | "No readiness issues detected at this block." | Tidak ada temuan di atas yang terpicu pada blok ini. | Tidak ada tindakan; simpan laporan sebagai catatan berkala. |

Contoh membaca: pada demo sintetis di Bab 4.2, satu-satunya temuan
adalah `info` tentang 1 minipool Prelaunch. Itu cocok dengan tabel
minipoolnya: satu minipool `Staking`, satu `Prelaunch`. Operator
tinggal menjalankan stake untuk minipool Prelaunch tersebut.

## 6. Perintah `liquidity`: snapshot likuiditas rETH

### 6.1 Sintaks dan opsi

```text
python3 -m rp_saturncheck liquidity [opsi]
```

Perintah ini tidak membutuhkan alamat node; ia membaca keadaan
protokol secara keseluruhan. Opsi umumnya sama dengan `readiness`,
ditambah dua opsi ekspor:

| Opsi | Arti |
|---|---|
| `--html <path>` | Tulis snapshot sebagai halaman HTML statis mandiri |
| `--csv <path>` | Tulis ekspor CSV datar (`metric,value_wei_or_raw,value_eth`) |
| `--network {mainnet,hoodi}` | Jaringan; default `mainnet` |
| `--rpc <url>` | Endpoint JSON-RPC sendiri |
| `--block <nomor>` | Paksa pembacaan pada nomor blok tertentu |
| `--out <path>` | Tulis JSON ke file (default: stdout) |
| `--markdown <path>` | Tulis Markdown ke file |
| `--fixture <path>` | Putar ulang fixture terekam (offline) |
| `--record <path>` | Rekam respons RPC live ke fixture |

Output `--help` lengkapnya:

```text
usage: rp_saturncheck liquidity [-h] [--html HTML] [--csv CSV]
                                [--network {hoodi,mainnet}] [--rpc RPC]
                                [--block BLOCK] [--out OUT]
                                [--markdown MARKDOWN] [--fixture FIXTURE]
                                [--record RECORD]
```

### 6.2 Contoh: snapshot lengkap empat format

```bash
python3 -m rp_saturncheck liquidity \
  --out liquidity.json --html liquidity.html \
  --csv liquidity.csv --markdown liquidity.md
```

Empat format untuk keperluan berbeda:

- **JSON** — data mentah lengkap (nilai wei persis) untuk diolah
  program lain.
- **HTML** — halaman statis mandiri (tanpa aset eksternal) untuk
  dibagikan atau diarsipkan; buka langsung di browser.
- **CSV** — tabel datar `metric,value_wei_or_raw,value_eth` untuk
  spreadsheet, pengarsipan berkala, dan membandingkan (diff) dua
  snapshot.
- **Markdown** — ringkasan terbaca manusia: angka kunci, temuan, dan
  penjelasan arti angka.

### 6.3 Contoh nyata: snapshot mainnet terekam (blok 26549646)

Repo menyertakan snapshot mainnet asli yang direkam 3 Des 2026:
`samples/liquidity-mainnet-sample.*` dengan fixture
`fixtures/liquidity_mainnet.json`. Reproduksi offline-nya:

```bash
python3 -m rp_saturncheck liquidity --fixture fixtures/liquidity_mainnet.json \
  --out liquidity.json --html liquidity.html \
  --csv liquidity.csv --markdown liquidity.md
```

Hasil CSV-nya identik byte-per-byte dengan
`samples/liquidity-mainnet-sample.csv`; hasil Markdown-nya sama
kecuali baris waktu pembuatan. Isi `liquidity.md` pada blok itu:

```markdown
# rETH liquidity snapshot

- Network: mainnet · Block: 26549646 · Generated: 2026-12-03T12:35:29.013981+00:00
- Exchange rate: 1 rETH = 1.176880 ETH
- Deposit pool: 0.336320 ETH (excess 0.000000 ETH, headroom 6021503.663680 ETH)
- Redemption collateral: 0.000000 ETH (burn capacity 0.000000 rETH)
- Queues: express 214 · standard 458

## Findings

- [info] Deposits are enabled: minting rETH at the protocol rate is open (minimum 0.010000 ETH, maximum single deposit 6021503.663680 ETH).
- [attention] Redemption collateral is effectively zero (10715351621 wei) at this block: rETH cannot be burned at the protocol rate right now, so exits depend on secondary-market liquidity until collateral refills.
- [info] 672 validator(s) are queued for user capital (express 214, standard 458); new deposits are assigned against this demand.
- [info] User balance is negative (-2687.663680 ETH): node operators have bonded more ETH into the validator queue than users have deposited, so new deposits are assigned against queued demand immediately.
```

Cara membaca snapshot nyata ini:

- **Exchange rate 1,176880 ETH per rETH** — nilai protokol 1 rETH
  saat itu. rETH bersifat non-rebasing: reward staking terakumulasi
  lewat kenaikan exchange rate ini dari waktu ke waktu.
- **Supply rETH 300.918,47** (dari CSV: `reth_total_supply`
  300918.470355). Nilai ETH totalnya ≈ supply × rate ≈ 354.194 ETH,
  cocok dengan `network_total_eth_balance` 354194.440173 di CSV yang
  sama — pemeriksaan silang yang bagus untuk memastikan snapshot
  konsisten.
- **Deposit pool hanya 0,336320 ETH** dengan **antrean 672 validator**
  (ekspres 214, standar 458): permintaan modal dari validator jauh
  melebihi ETH pengguna yang menunggu. Deposit baru langsung
  teralokasi ke antrean.
- **User balance negatif −2.687,663680 ETH** — dijelaskan di Bab 6.4.
- **Kolateral penebusan efektif nol** (10.715.351.621 wei): pada blok
  itu rETH tidak bisa di-burn pada rate protokol; keluar lewat pasar
  sekunder adalah satu-satunya jalan sampai kolateral terisi lagi
  dari excess deposit pool atau exit validator.

### 6.4 Membaca deposit pool dan user balance negatif

Snapshot melaporkan tiga saldo deposit pool:

- **`balance`** — total ETH yang dipegang deposit pool.
- **`node_balance`** — bagian saldo berupa bond ETH operator yang
  menunggu di antrean validator.
- **`user_balance`** — saldo sisi pengguna, dihitung protokol sebagai
  `balance − node_balance`. Nilai ini **bertanda (signed, int256)**
  dan bisa negatif.

User balance negatif **bukan kesalahan akuntansi**. Artinya operator
sudah membonding lebih banyak ETH ke antrean validator daripada ETH
yang didepositkan pengguna: validator menunggu modal pengguna.
Konsekuensinya, deposit pengguna baru langsung teralokasi untuk
memenuhi antrean itu, dan excess balance (ETH pool di atas yang bisa
diserap antrean) menjadi nol — seperti pada contoh nyata di atas:
pool 0,336320 ETH, node balance 2.688 ETH, user balance
−2.687,663680 ETH, excess 0.

Angka turunan lain yang dilaporkan:

- **`maximum_deposit_amount` / headroom** — deposit tunggal terbesar
  yang diterima protokol saat ini, dibaca langsung dari kontrak
  (`getMaximumDepositAmount()`): batas ukuran pool dikurangi user
  balance bertanda. Pada contoh nyata: 6.021.503,663680 ETH.
- **`redemption_capacity_eth`** — ETH yang segera tersedia untuk
  penebusan rETH: saldo ETH kontrak rETH ditambah excess deposit
  pool (= total collateral).
- **`max_redeemable_reth`** — rETH maksimum yang bisa di-burn pada
  rate protokol dengan kolateral yang ada.
- **`collateral_share_of_supply_pct`** — kolateral sebagai persen
  dari total supply rETH.

### 6.5 Pengaturan deposit dan saldo jaringan

Snapshot juga melaporkan:

- **Deposit settings** — deposit diaktifkan atau tidak, deposit
  minimum (0,010000 ETH pada contoh nyata), batas ukuran deposit
  pool (6.000.000 ETH), dan deposit fee (0,000500 = 0,05%).
- **rETH** — exchange rate, total collateral, collateral rate, total
  supply, nilai ETH dari 1 rETH, nilai rETH dari 1 ETH (0,849705
  pada contoh nyata), dan saldo ETH kontrak rETH.
- **Network balances** — total ETH protokol, total supply rETH
  menurut kontrak network balances, blok dan timestamp pembaruan
  saldo terakhir, serta ETH utilisation rate (0,994019 = 99,40% ETH
  protokol sedang distake pada contoh nyata).

Perhatikan bahwa `network_total_reth_supply` bisa sedikit berbeda
dari `reth_total_supply`: yang pertama berasal dari kontrak network
balances yang diperbarui berkala oleh oracle, yang kedua dibaca
langsung dari token rETH. Selisih kecil adalah hal normal.

## 7. Membaca temuan snapshot liquidity

| Level | Temuan | Artinya |
|---|---|---|
| attention | "Deposits are currently disabled by protocol settings…" | Mint rETH pada rate protokol sedang ditutup pengaturan protokol. |
| info | "Deposits are enabled: minting rETH at the protocol rate is open (minimum …, maximum single deposit …)." | Mint terbuka; batas minimum dan maksimum deposit tunggal ditampilkan. |
| attention | "Redemption collateral is effectively zero (… wei) at this block…" | Kolateral di bawah 0,01 ETH: burn pada rate protokol tidak bisa settle sekarang; exit bergantung likuiditas pasar sekunder sampai kolateral terisi lagi. |
| info | "Redemption collateral is X ETH, enough to burn up to Y rETH…" | Kapasitas burn pada rate protokol saat ini. |
| info | "Both validator queues are empty…" | Tidak ada validator menunggu modal; deposit baru menunggu di pool. |
| info | "N validator(s) are queued for user capital (express …, standard …)…" | Deposit baru teralokasi terhadap permintaan antrean ini; antrean ekspres dilayani lebih dulu. |
| info | "User balance is negative (… ETH)…" | Bond operator di antrean melebihi deposit pengguna (Bab 6.4). |
| attention | "The deposit pool is at its configured size cap…" | Pool mencapai batas ukuran; deposit bisa terbatas sampai alokasi menguras pool. |

Snapshot bersifat deskriptif: ia melaporkan kondisi pada blok
tersebut dan tidak menyarankan mint, redeem, atau transaksi apa pun.

## 8. Mode fixture dan reproduksi offline

Fixture adalah file JSON berisi rekaman respons RPC (method +
parameter → hasil) beserta nomor blok rekamannya. Mode fixture
memutar ulang rekaman itu tanpa jaringan, sehingga laporan yang
sama bisa dihasilkan ulang persis kapan pun — berguna untuk audit,
tes, dan belajar.

Fixture yang disertakan repo:

| File | Jenis | Isi |
|---|---|---|
| `fixtures/mainnet_sample.json` | rekaman asli | Readiness node `0x732383f65284c683d8707d74589a8cb0d7bfa1ef`, blok 26545178 |
| `fixtures/liquidity_mainnet.json` | rekaman asli | Liquidity mainnet, blok 26549646 |
| `fixtures/synthetic_mainnet.json` | sintetis | Readiness dengan nilai karangan untuk tes/demo |
| `fixtures/liquidity_synthetic.json` | sintetis | Liquidity dengan nilai karangan untuk tes/demo |

Fixture sintetis **bukan data chain**; field `note` di dalamnya
menyatakan nilai-nilainya karangan. Jangan mengutip angka sintetis
sebagai keadaan protokol.

Membuat fixture sendiri dari laporan live:

```bash
python3 -m rp_saturncheck liquidity --record my-fixture.json --out liquidity.json
python3 -m rp_saturncheck liquidity --fixture my-fixture.json --out liquidity.json
```

Perintah pertama membaca chain live sambil merekam setiap respons
RPC; perintah kedua mereproduksi laporan yang sama secara offline.
Rekaman ditulis bertahap setiap panggilan, jadi run yang terputus di
tengah tetap meninggalkan fixture parsial yang bisa dipakai.

Dua hal yang perlu diketahui tentang mode fixture:

- Waktu `generated_at` selalu waktu saat laporan dibuat, jadi hasil
  reproduksi berbeda dari sample hanya pada baris waktu tersebut;
  seluruh angka chain identik.
- Bila fixture tidak punya rekaman untuk suatu permintaan (mis.
  fixture readiness dipakai untuk perintah liquidity), alat berhenti
  dengan galat `fixture has no recording for ...`. Gunakan fixture
  yang sesuai dengan perintahnya.

Fixture sintetis bisa dibuat ulang dengan:

```bash
python3 fixtures/make_synthetic_fixture.py
python3 fixtures/make_synthetic_liquidity_fixture.py
```

## 9. Troubleshooting

### 9.1 Galat RPC dan rate limit

Satu laporan readiness melakukan puluhan panggilan `eth_call`
(resolusi kontrak, registrasi, staking, minipool, megapool, konteks
protokol; jumlahnya tumbuh bersama jumlah minipool dan validator).
Endpoint publik bisa membatasi laju (rate limit) atau menolak
permintaan beruntun. Klien RPC bawaan mencoba ulang sampai 3 kali
dengan jeda bertingkat (1 lalu 2 detik) untuk galat jaringan
sementara, lalu berhenti dengan pesan `RpcError: eth_call failed
after 3 attempts: ...` atau meneruskan pesan galat dari server.

Penanganan:

1. Tunggu sebentar lalu jalankan ulang — rate limit biasanya
   sementara.
2. Gunakan endpoint sendiri: `--rpc <url>` (mis. node lokal, atau
   penyedia RPC yang Anda punya akunnya). Ini cara paling andal
   untuk pemakaian rutin dan untuk node dengan banyak
   minipool/validator.
3. Untuk blok lama (`--block`), pastikan endpoint mendukung
   pembacaan historis (archive). Endpoint non-archive akan menolak
   atau mengembalikan galat untuk blok di luar jendela simpanannya.

Endpoint default: mainnet `https://ethereum-rpc.publicnode.com`,
Hoodi `https://rpc.hoodi.ethpandaops.io`.

### 9.2 "Address is not a registered Rocket Pool node"

Alamat tidak terdaftar sebagai node pada jaringan yang dipilih.
Periksa: jaringan benar (`--network`), alamat adalah alamat node
(bukan alamat withdrawal atau wallet biasa), dan node memang sudah
terdaftar. Laporan untuk alamat tak terdaftar tetap dihasilkan
dengan temuan `critical` — itu perilaku yang benar, bukan kerusakan
alat.

### 9.3 Daftar minipool/validator terpotong

Daftar per-minipool dibatasi 64 entri dan per-validator 128 entri
agar laporan tetap ringkas dan jumlah panggilan RPC terkendali.
Hitungan total selalu akurat; laporan menandai pemotongan dengan
baris "List truncated at 64 of N minipools" (JSON: `"truncated":
true` / `"validators_truncated": true`). Temuan dihitung dari
daftar yang ditampilkan, jadi untuk node sangat besar periksa juga
hitungan agregatnya (mis. `locked_validators` di bagian megapool
dibaca langsung dari kontrak dan selalu lengkap).

### 9.4 Angka berbeda dari block explorer

Perbedaan tersering disebabkan blok yang berbeda: explorer
menampilkan keadaan terkini, laporan memaku satu blok. Samakan
dengan `--block <nomor>` yang sama dengan blok yang Anda lihat di
explorer. Perbedaan lain: nilai dalam JSON adalah wei persis,
sedangkan Markdown membulatkan tampilan ke 6 desimal ETH.

### 9.5 Hoodi vs mainnet

| | Mainnet | Hoodi |
|---|---|---|
| Chain ID | 1 | 560048 |
| RocketStorage | `0x1d8f8f00cfa6758d7bE78336684788Fb0ee0Fa46` | `0x594Fb75D3dc2DFa0150Ad03F99F97817747dd4E1` |
| RPC default | `https://ethereum-rpc.publicnode.com` | `https://rpc.hoodi.ethpandaops.io` |
| Nilai ETH | ETH asli | ETH testnet (tanpa nilai uang) |

Node, minipool, dan megapool di Hoodi terpisah sepenuhnya dari
mainnet. Laporan Hoodi berguna untuk menguji prosedur operator
sebelum menjalankannya di mainnet.

## 10. Konteks upgrade Saturn

Upgrade Saturn memperkenalkan **megapool**: satu kontrak per node
yang menampung banyak validator sekaligus, menggantikan pola satu
kontrak minipool per validator. Hal-hal era Saturn yang terlihat di
laporan rp-saturncheck:

- **Bond 4 ETH per validator megapool.** Kebutuhan bond dibaca
  langsung dari kontrak (`getBondRequirement` /
  `getNewValidatorBondRequirement`), jadi laporan selalu menampilkan
  angka yang berlaku pada blok tersebut. Minipool legacy memakai
  bond 8 atau 16 ETH.
- **Antrean modal dua tingkat.** Validator megapool baru masuk
  antrean ekspres (bila node punya tiket ekspres) atau antrean
  standar, menunggu modal pengguna dari deposit pool. Laporan
  menampilkan panjang kedua antrean dan status tiket node.
- **Delegate megapool.** Logika megapool berjalan lewat delegate
  yang bisa kedaluwarsa; laporan memeriksa `getDelegateExpired()`
  dan memberi temuan `attention` bila kedaluwarsa.
- **Utang dan validator terkunci.** Megapool bisa menanggung utang
  (dilunasi dari reward) dan validator bisa terkunci bila exit-nya
  ditantang. Keduanya dilaporkan sebagai temuan `attention`.
- **Minipool legacy tetap didukung.** Node lama tetap menjalankan
  minipool; laporan menampilkan keduanya berdampingan, termasuk
  stake RPL legacy dan minimumnya yang hanya relevan bagi node
  berbonding minipool.

Karena semua alamat kontrak diselesaikan lewat RocketStorage pada
blok laporan, alat ini mengikuti upgrade kontrak berikutnya tanpa
perlu mengubah kode selama antarmuka (interface) yang dibacanya
tidak berubah.

## 11. Glosarium

| Istilah | Arti |
|---|---|
| **rETH** | Token staking likuid Rocket Pool. Non-rebasing: reward terakumulasi lewat kenaikan exchange rate terhadap ETH. |
| **Exchange rate** | Nilai ETH dari 1 rETH pada rate protokol (`getExchangeRate()`). |
| **Megapool** | Kontrak era Saturn per node yang menampung banyak validator; bond 4 ETH per validator. |
| **Minipool** | Kontrak legacy per validator (bond 8/16 ETH). Status: Initialised, Prelaunch, Staking, Withdrawable, Dissolved. |
| **Deposit pool** | Pool ETH pengguna yang menunggu dialokasikan ke validator; sumber modal pengguna dan excess untuk kolateral rETH. |
| **Bond** | ETH milik operator yang dikunci per validator sebagai jaminan. |
| **Borrowed ETH** | ETH pengguna yang dipasangkan terhadap bond operator. |
| **Collateral (rETH)** | ETH yang segera tersedia untuk menebus (burn) rETH pada rate protokol: saldo kontrak rETH + excess deposit pool. |
| **Collateralisation ratio** | Perbandingan nilai stake RPL terhadap ETH pinjaman; memengaruhi porsi reward legacy. |
| **RPL stake** | RPL yang dikunci operator sebagai kolateral tambahan; terbagi stake megapool dan legacy. |
| **Express ticket** | Tiket sekali pakai yang memberi validator megapool baru prioritas antrean modal. |
| **Deposit credit** | Kredit ETH node yang bisa dipakai ulang untuk validator baru tanpa deposit segar. |
| **Delegate** | Kontrak logika megapool yang ditunjuk proxy megapool; bisa kedaluwarsa dan perlu diupgrade. |
| **Locked validator** | Validator megapool yang exit-nya ditantang sehingga terkunci; butuh perhatian operator. |
| **Megapool debt** | Utang megapool (mis. dari penalti) yang dilunasi dari reward sebelum distribusi. |
| **RocketStorage** | Registri on-chain berisi alamat semua kontrak protokol; rp-saturncheck menyelesaikan alamat dari sini. |
| **eth_call** | Panggilan baca JSON-RPC ke kontrak tanpa transaksi; satu-satunya cara alat ini membaca chain (plus `eth_blockNumber`/`eth_getBalance`). |
| **Fixture** | File JSON rekaman respons RPC untuk reproduksi offline. |
| **Wei** | Satuan terkecil ETH (1 ETH = 10^18 wei). Nilai JSON laporan adalah wei persis; Markdown menampilkan ETH 6 desimal. |
| **Pinned block** | Nomor blok tunggal tempat seluruh nilai laporan dibaca, agar laporan dapat direproduksi. |

## 12. FAQ

**Apakah alat ini aman dijalankan?**
Ya. Alat ini read-only: tidak meminta kunci, tidak menandatangani,
tidak mengirim transaksi. Ia hanya membaca data publik lewat RPC.
Tetap perlakukan endpoint RPC seperti sumber data mana pun: untuk
keputusan penting, cocokkan angka laporan dengan block explorer
pada blok yang sama.

**Bisakah memeriksa node milik orang lain?**
Bisa. Semua data yang dibaca publik on-chain; laporan untuk alamat
node mana pun bisa dibuat tanpa izin khusus.

**Kenapa laporan saya berbeda dari sample di repo?**
Sample adalah rekaman pada blok tertentu (readiness blok 26545178,
liquidity blok 26549646). Keadaan chain berubah setiap blok.
Reproduksi persis sample dengan fixture-nya (Bab 8); laporan live
akan menunjukkan blok terbaru.

**Apa bedanya fixture sintetis dan rekaman asli?**
Fixture sintetis berisi nilai karangan untuk tes dan demo; field
`note`-nya menyatakannya secara eksplisit. Fixture rekaman asli
(`mainnet_sample.json`, `liquidity_mainnet.json`) adalah respons
chain sungguhan pada blok yang tertera.

**Apakah snapshot liquidity menyarankan saya mint atau redeem rETH?**
Tidak. Snapshot melaporkan kondisi bertanggal saja: apakah deposit
terbuka, berapa kapasitas burn, seberapa panjang antrean. Keputusan
transaksi sepenuhnya milik pembaca.

**Bahasa apa output laporannya?**
Bahasa Inggris, termasuk teks temuan dan penjelasan "What these
numbers mean". Panduan ini menjelaskan arti setiap bagian dalam
Bahasa Indonesia.

**Bagaimana cara mengarsipkan laporan berkala?**
Jalankan snapshot dengan `--record` dan simpan JSON/CSV beserta
fixture-nya. CSV dirancang untuk dibandingkan antarwaktu (diff),
dan fixture membuat setiap arsip bisa direproduksi persis.

**Lisensi?**
MIT — lihat file `LICENSE` di repo.

---

Dokumentasi resmi Rocket Pool: https://docs.rocketpool.net/ —
antarmuka kontrak mengikuti
https://github.com/rocket-pool/rocketpool (`contracts/interface/`).
