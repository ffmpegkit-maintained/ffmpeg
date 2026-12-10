package dev.ffmpegkit.smoke

import android.app.Activity
import android.os.Bundle
import android.util.Log
import java.io.File

/**
 * WhisperKit s'exécute-t-il vraiment, sur l'architecture de cet appareil ?
 *
 * ## Pourquoi cette épreuve existe
 *
 * Le 2026-12-01, `x86_64` a été activé sur les paliers payants : jusque-là ils ne
 * portaient qu'`arm64-v8a`, alors que la gamme gratuite portait les deux. Un acheteur
 * sur émulateur Intel obtenait un `UnsatisfiedLinkError` avec le produit qu'il venait
 * de payer.
 *
 * `libwhisperkit.so` a donc été compilée pour x86_64 **pour la première fois ce
 * jour-là**. [SmokeActivity] et [AcceptanceActivity] ont confirmé que l'AAR se charge
 * et que FFmpeg tourne — mais **ni l'une ni l'autre n'appelle WhisperKit**. La
 * bibliothèque était livrée sans avoir jamais été exécutée sur cette architecture.
 *
 * ⚠️ C'est précisément la forme de trou que ce projet passe son temps à fermer : une
 * garde qui ne regarde pas un endroit rend un verdict de succès pour cet endroit-là.
 *
 * ## Ce que cette épreuve établit, et ce qu'elle n'établit pas
 *
 * Elle établit que le modèle se charge, que l'inférence s'exécute de bout en bout et
 * que le processus survit — sur l'architecture courante, avec les instructions SIMD
 * que le compilateur a choisies pour elle.
 *
 * Elle **n'établit pas** la justesse de la transcription : l'entrée est du silence, et
 * le texte attendu est vide ou proche du vide. Mesurer la justesse demanderait un
 * échantillon de parole et une référence — c'est le travail de
 * `whisper-demo-android`, pas celui-ci.
 *
 * Le silence est un choix, pas une facilité : il est reproductible, il ne dépend
 * d'aucun fichier audio à transporter, et il exerce exactement le chemin qui nous
 * intéresse — chargement du modèle, mel, encodeur, décodeur, retour en Java.
 *
 * ```
 * adb push whisper.bin /sdcard/Android/data/dev.ffmpegkit.smoke/files/whisper.bin
 * adb shell am start -S -n dev.ffmpegkit.smoke/.WhisperActivity
 * adb logcat -d -s WHISPER
 * ```
 */
class WhisperActivity : Activity() {

    private val lignes = StringBuilder()

    private fun dire(s: String) {
        Log.i(TAG, s)
        lignes.append(s).append('\n')
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Thread { executer() }.start()
    }

    private fun executer() {
        dire("--- DEBUT ---")
        dire("abi       ${android.os.Build.SUPPORTED_ABIS.joinToString(",")}")

        val modele = File(getExternalFilesDir(null), "whisper.bin")
        if (!modele.isFile) {
            dire("0 MODELE ABSENT ${modele.absolutePath}")
            dire("--- BILAN : NON CONCLUANT, pas de modele ---")
            ecrire()
            return
        }
        dire("modele    ${modele.name} ${modele.length() / 1_000_000} Mo")

        var echecs = 0

        // 1. La bibliotheque se charge-t-elle, et le modele s'ouvre-t-il ?
        val kit = try {
            val k = Class.forName("com.arthenica.ffmpegkit.WhisperKit")
                .getMethod("createFromFile", String::class.java)
                .invoke(null, modele.absolutePath)
            dire("1 CHARGEMENT OK")
            k
        } catch (t: Throwable) {
            // ⚠️ On rapporte la cause profonde : un UnsatisfiedLinkError arrive
            // enveloppe dans une InvocationTargetException, et le message de surface
            // ne dirait rien de l'architecture.
            var c: Throwable? = t
            while (c?.cause != null) c = c.cause
            dire("1 CHARGEMENT ECHEC ${c?.javaClass?.simpleName} : ${c?.message}")
            dire("--- BILAN : 1 ECHEC ---")
            ecrire()
            return
        }

        // 2. L'inference s'execute-t-elle de bout en bout ?
        //    2 secondes de silence a 16 kHz, ce que whisper.cpp attend.
        val silence = FloatArray(16_000 * 2)
        try {
            val t0 = System.nanoTime()
            val texte = kit.javaClass
                .getMethod("transcribe", FloatArray::class.java)
                .invoke(kit, silence) as String?
            val ms = (System.nanoTime() - t0) / 1_000_000
            dire("2 INFERENCE OK ${ms} ms, ${texte?.length ?: 0} caracteres rendus")
            dire("   texte=\"${(texte ?: "").trim().take(60)}\"")
        } catch (t: Throwable) {
            var c: Throwable? = t
            while (c?.cause != null) c = c.cause
            echecs++
            dire("2 INFERENCE ECHEC ${c?.javaClass?.simpleName} : ${c?.message}")
        }

        // 3. Un second passage, parce qu'un plantage au deuxieme appel est un defaut
        //    classique de gestion de contexte natif -- et invisible en n'appelant
        //    qu'une fois.
        try {
            kit.javaClass.getMethod("transcribe", FloatArray::class.java)
                .invoke(kit, FloatArray(16_000))
            dire("3 SECOND APPEL OK")
        } catch (t: Throwable) {
            var c: Throwable? = t
            while (c?.cause != null) c = c.cause
            echecs++
            dire("3 SECOND APPEL ECHEC ${c?.javaClass?.simpleName} : ${c?.message}")
        }

        // 4. La liberation ne doit pas planter, et le processus doit survivre.
        try {
            (kit as? java.io.Closeable)?.close()
            dire("4 FERMETURE OK")
        } catch (t: Throwable) {
            echecs++
            dire("4 FERMETURE ECHEC ${t.javaClass.simpleName} : ${t.message}")
        }

        dire(if (echecs == 0) "--- BILAN : TOUT OK ---" else "--- BILAN : $echecs ECHEC(S) ---")
        ecrire()
    }

    private fun ecrire() {
        try {
            File(getExternalFilesDir(null), "whisper.txt").writeText(lignes.toString())
        } catch (t: Throwable) {
            Log.i(TAG, "ecriture du rapport impossible : ${t.message}")
        }
    }

    private companion object {
        const val TAG = "WHISPER"
    }
}
