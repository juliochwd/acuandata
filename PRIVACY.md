# Privacy policy / Kebijakan privasi

Last updated: 23 December 2026. [Bahasa Indonesia](#bahasa-indonesia)

## English

AcuanData runs on your computer. The developer operates no server and receives nothing from you: no questions, no
results, no key, no usage statistics.

**What is sent, and to whom.** To answer a question, AcuanData sends search words, table and region codes, and your BPS
API key to `webapi.bps.go.id`, which is run by Badan Pusat Statistik (BPS). BPS can log your key, IP address, the
requested addresses and the time, and handles them under [its own terms](https://webapi.bps.go.id/developer/).

**The AI application** you use, such as Claude, Codex or ChatGPT, processes your conversation and the results under its
own privacy policy. AcuanData does not read your chat history, memory, or files. The one exception is a manuscript you ask it
to check, which is read on your computer and not sent anywhere by AcuanData.

**What is stored on your computer.**

| What | Where | How long |
|---|---|---|
| API key | The credential store of the application, or `~/.config/acuandata/bps_api_key`, readable only by you | Until you remove it |
| Answers from BPS, without your key | `~/.cache/acuandata`, on Windows `%LOCALAPPDATA%\acuandata` | Reused for up to seven days. Older files are removed at the next use, and the last ones stay until you delete them |
| Datasets you save | `Documents/AcuanData` or the folder you choose | Until you delete them |

**The optional library extension** (`extensions/library`) is separate and not installed with AcuanData. It works on
your computer. Only if you choose Nemotron with `ACUANDATA_LIBRARY_MODELS=nemotron`, it sends your questions, the concept notes and the text of the publications you add to
`openrouter.ai`, which passes them to NVIDIA. For these free models NVIDIA logs the use and may use it to improve its products,
so do not enter personal or confidential text. An OpenRouter key alone sends nothing. The local model is downloaded once from `huggingface.co`. The extension stores its files in
`~/.local/share/acuandata/library` and `~/.cache/acuandata/library` until you delete them.

**Your choices.** Set `ACUANDATA_CACHE=off` to store no answers. Delete the folders above at any time. Remove your key by
deleting the file or the plugin setting, and revoke it on the BPS developer page.

**Contact.** Open an issue at <https://github.com/juliochwd/acuandata/issues>. Do not post personal data or keys there.

## Bahasa Indonesia

AcuanData berjalan di komputer Anda. Pengembang tidak memiliki server dan tidak menerima apa pun dari Anda: tidak ada
pertanyaan, hasil, key, atau statistik pemakaian.

**Yang dikirim, dan kepada siapa.** Untuk menjawab pertanyaan, AcuanData mengirim kata pencarian, kode tabel dan wilayah,
serta API key BPS Anda ke `webapi.bps.go.id` yang dikelola BPS. BPS dapat mencatat key, alamat IP, alamat yang diminta,
dan waktunya, sesuai [ketentuan BPS](https://webapi.bps.go.id/developer/).

**Aplikasi AI** yang Anda pakai, seperti Claude, Codex, atau ChatGPT, memproses percakapan dan hasilnya sesuai kebijakan
privasinya sendiri. AcuanData tidak membaca riwayat percakapan, memori, atau berkas Anda. Satu-satunya pengecualian adalah
naskah yang Anda minta untuk diperiksa. Naskah itu dibaca di komputer Anda dan tidak dikirim ke mana pun oleh AcuanData.

**Yang disimpan di komputer Anda.** API key tersimpan di penyimpanan rahasia aplikasi atau di
`~/.config/acuandata/bps_api_key` yang hanya dapat dibaca oleh Anda, sampai Anda menghapusnya. Jawaban BPS tersimpan tanpa
key di `~/.cache/acuandata` (di Windows `%LOCALAPPDATA%\acuandata`) dan dipakai ulang paling lama tujuh hari. Berkas yang
lebih tua dihapus saat pemakaian berikutnya, dan yang terakhir tetap ada sampai Anda menghapusnya. Dataset yang Anda simpan
berada di `Documents/AcuanData` atau folder pilihan Anda.

**Ekstensi pustaka** (`extensions/library`) bersifat pilihan dan tidak ikut terpasang bersama AcuanData. Ekstensi ini bekerja di
komputer Anda. Hanya bila Anda memilih Nemotron dengan `ACUANDATA_LIBRARY_MODELS=nemotron`, ekstensi itu mengirim pertanyaan Anda, catatan konsep, dan teks publikasi yang Anda tambahkan ke
`openrouter.ai`, yang meneruskannya ke NVIDIA. Untuk model gratis ini NVIDIA mencatat pemakaian dan dapat memakainya untuk
memperbaiki produknya, jadi jangan memasukkan teks pribadi atau rahasia. Key
OpenRouter saja tidak mengirim apa pun. Model lokal diunduh sekali dari `huggingface.co`. Berkasnya
tersimpan di `~/.local/share/acuandata/library` dan `~/.cache/acuandata/library` sampai Anda menghapusnya.

**Pilihan Anda.** Atur `ACUANDATA_CACHE=off` agar jawaban tidak disimpan. Hapus folder di atas kapan saja. Hapus key dari
berkas atau pengaturan plugin, dan cabut lewat halaman pengembang BPS.

**Kontak.** Buat laporan di <https://github.com/juliochwd/acuandata/issues>. Jangan menulis data pribadi atau key di sana.
