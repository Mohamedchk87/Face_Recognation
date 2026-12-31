package com.example.myapplication;

import android.Manifest;
import android.content.ContentValues;
import android.content.Context;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.ImageFormat;
import android.graphics.SurfaceTexture;
import android.hardware.camera2.CameraAccessException;
import android.hardware.camera2.CameraCaptureSession;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraDevice;
import android.hardware.camera2.CameraManager;
import android.hardware.camera2.CaptureRequest;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.media.Image;
import android.media.ImageReader;
import android.media.MediaScannerConnection;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.HandlerThread;
import android.provider.MediaStore;
import android.util.Size;
import android.util.SparseIntArray;
import android.view.Surface;
import android.view.TextureView;
import android.view.View;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.TextView;
import android.widget.Toast;

import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.ByteBuffer;
import java.util.Arrays;

public class MainActivity extends AppCompatActivity {

    private static final int CODE_PERMISSION = 100;
    private static final String ADRESSE_SERVEUR = "https://reconnaissance-visages.onrender.com/reconnaitre";
    private static final SparseIntArray ORIENTATIONS = new SparseIntArray();
    static {
        ORIENTATIONS.append(Surface.ROTATION_0, 90);
        ORIENTATIONS.append(Surface.ROTATION_90, 0);
        ORIENTATIONS.append(Surface.ROTATION_180, 270);
        ORIENTATIONS.append(Surface.ROTATION_270, 180);
    }

    private TextureView textureView;
    private ImageView image;
    private Button boutonPhoto;
    private TextView texteResultat;

    private CameraDevice cameraDevice;
    private CameraCaptureSession session;
    private ImageReader imageReader;
    private Size tailleApercu;
    private int orientationCapteur;
    private HandlerThread thread;
    private Handler handler;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        textureView = (TextureView) findViewById(R.id.textureView);
        image = (ImageView) findViewById(R.id.image1);
        boutonPhoto = (Button) findViewById(R.id.boutonPhoto);
        texteResultat = (TextView) findViewById(R.id.texteResultat);

        boutonPhoto.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                prendrePhoto();
            }
        });
    }

    @Override
    protected void onResume() {
        super.onResume();
        thread = new HandlerThread("CameraThread");
        thread.start();
        handler = new Handler(thread.getLooper());

        if (textureView.isAvailable()) {
            ouvrirCamera();
        } else {
            textureView.setSurfaceTextureListener(new TextureView.SurfaceTextureListener() {
                @Override
                public void onSurfaceTextureAvailable(SurfaceTexture s, int w, int h) {
                    ouvrirCamera();
                }
                @Override
                public void onSurfaceTextureSizeChanged(SurfaceTexture s, int w, int h) { }
                @Override
                public boolean onSurfaceTextureDestroyed(SurfaceTexture s) { return true; }
                @Override
                public void onSurfaceTextureUpdated(SurfaceTexture s) { }
            });
        }
    }

    @Override
    protected void onPause() {
        fermerCamera();
        if (thread != null) {
            thread.quitSafely();
            thread = null;
            handler = null;
        }
        super.onPause();
    }

    // ---------- Ouverture de la camera ----------
    private void ouvrirCamera() {
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA)
                != PackageManager.PERMISSION_GRANTED) {
            ActivityCompat.requestPermissions(this,
                    new String[]{Manifest.permission.CAMERA}, CODE_PERMISSION);
            return;
        }
        try {
            CameraManager manager = (CameraManager) getSystemService(Context.CAMERA_SERVICE);
            String cameraId = manager.getCameraIdList()[0];
            CameraCharacteristics car = manager.getCameraCharacteristics(cameraId);
            StreamConfigurationMap map =
                    car.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
            orientationCapteur = car.get(CameraCharacteristics.SENSOR_ORIENTATION);

            tailleApercu = choisirTaille(map.getOutputSizes(SurfaceTexture.class), 1280);
            Size taillePhoto = choisirTaille(map.getOutputSizes(ImageFormat.JPEG), 1920);

            imageReader = ImageReader.newInstance(taillePhoto.getWidth(),
                    taillePhoto.getHeight(), ImageFormat.JPEG, 2);
            imageReader.setOnImageAvailableListener(new ImageReader.OnImageAvailableListener() {
                @Override
                public void onImageAvailable(ImageReader reader) {
                    Image img = reader.acquireLatestImage();
                    if (img == null) return;
                    ByteBuffer buffer = img.getPlanes()[0].getBuffer();
                    byte[] octets = new byte[buffer.remaining()];
                    buffer.get(octets);
                    img.close();

                    enregistrerDansGalerie(octets);

                    BitmapFactory.Options options = new BitmapFactory.Options();
                    options.inSampleSize = 2;
                    final Bitmap bitmap = BitmapFactory.decodeByteArray(octets, 0, octets.length, options);
                    runOnUiThread(new Runnable() {
                        @Override
                        public void run() {
                            image.setImageBitmap(bitmap);
                        }
                    });

                    envoyerAuServeur(octets);
                }
            }, handler);

            manager.openCamera(cameraId, new CameraDevice.StateCallback() {
                @Override
                public void onOpened(@NonNull CameraDevice camera) {
                    cameraDevice = camera;
                    creerApercu();
                }
                @Override
                public void onDisconnected(@NonNull CameraDevice camera) {
                    camera.close();
                    cameraDevice = null;
                }
                @Override
                public void onError(@NonNull CameraDevice camera, int error) {
                    camera.close();
                    cameraDevice = null;
                }
            }, handler);
        } catch (CameraAccessException e) {
            e.printStackTrace();
        }
    }

    // Choisit la plus grande taille dont la largeur ne depasse pas largeurMax
    private Size choisirTaille(Size[] tailles, int largeurMax) {
        Size meilleure = null;
        for (Size s : tailles) {
            if (s.getWidth() <= largeurMax) {
                if (meilleure == null
                        || (long) s.getWidth() * s.getHeight()
                        > (long) meilleure.getWidth() * meilleure.getHeight()) {
                    meilleure = s;
                }
            }
        }
        return meilleure != null ? meilleure : tailles[0];
    }

    // ---------- Apercu ----------
    private void creerApercu() {
        try {
            SurfaceTexture texture = textureView.getSurfaceTexture();
            texture.setDefaultBufferSize(tailleApercu.getWidth(), tailleApercu.getHeight());
            Surface surfaceApercu = new Surface(texture);

            final CaptureRequest.Builder builder =
                    cameraDevice.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);
            builder.addTarget(surfaceApercu);

            cameraDevice.createCaptureSession(
                    Arrays.asList(surfaceApercu, imageReader.getSurface()),
                    new CameraCaptureSession.StateCallback() {
                        @Override
                        public void onConfigured(@NonNull CameraCaptureSession s) {
                            if (cameraDevice == null) return;
                            session = s;
                            try {
                                builder.set(CaptureRequest.CONTROL_AF_MODE,
                                        CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE);
                                session.setRepeatingRequest(builder.build(), null, handler);
                            } catch (CameraAccessException e) {
                                e.printStackTrace();
                            }
                        }
                        @Override
                        public void onConfigureFailed(@NonNull CameraCaptureSession s) { }
                    }, handler);
        } catch (CameraAccessException e) {
            e.printStackTrace();
        }
    }

    // ---------- Prise de photo ----------
    private void prendrePhoto() {
        if (cameraDevice == null || session == null) {
            Toast.makeText(this, "Camera pas prete", Toast.LENGTH_SHORT).show();
            return;
        }
        try {
            CaptureRequest.Builder builder =
                    cameraDevice.createCaptureRequest(CameraDevice.TEMPLATE_STILL_CAPTURE);
            builder.addTarget(imageReader.getSurface());
            builder.set(CaptureRequest.CONTROL_AF_MODE,
                    CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE);

            int rotation = getWindowManager().getDefaultDisplay().getRotation();
            int orientation = (ORIENTATIONS.get(rotation) + orientationCapteur + 270) % 360;
            builder.set(CaptureRequest.JPEG_ORIENTATION, orientation);

            session.capture(builder.build(), null, handler);
        } catch (CameraAccessException e) {
            e.printStackTrace();
        }
    }

    // ---------- Enregistrement dans la galerie ----------
    private void enregistrerDansGalerie(byte[] octets) {
        String nom = "photo_" + System.currentTimeMillis() + ".jpg";
        try {
            OutputStream sortie;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                ContentValues valeurs = new ContentValues();
                valeurs.put(MediaStore.Images.Media.DISPLAY_NAME, nom);
                valeurs.put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg");
                valeurs.put(MediaStore.Images.Media.RELATIVE_PATH,
                        Environment.DIRECTORY_PICTURES + "/MonAppli");
                Uri uri = getContentResolver().insert(
                        MediaStore.Images.Media.EXTERNAL_CONTENT_URI, valeurs);
                if (uri == null) throw new Exception("insert null");
                sortie = getContentResolver().openOutputStream(uri);
            } else {
                File dossier = new File(Environment.getExternalStoragePublicDirectory(
                        Environment.DIRECTORY_PICTURES), "MonAppli");
                dossier.mkdirs();
                File fichier = new File(dossier, nom);
                sortie = new FileOutputStream(fichier);
                MediaScannerConnection.scanFile(this,
                        new String[]{fichier.getAbsolutePath()}, null, null);
            }
            sortie.write(octets);
            sortie.close();
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    Toast.makeText(MainActivity.this, "Photo enregistree dans la galerie",
                            Toast.LENGTH_SHORT).show();
                }
            });
        } catch (Exception e) {
            e.printStackTrace();
            final String message = e.toString();
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    Toast.makeText(MainActivity.this, "Erreur d'enregistrement : " + message,
                            Toast.LENGTH_LONG).show();
                }
            });
        }
    }

    // ---------- Envoi vers le serveur + resultat de reconnaissance ----------
    private void envoyerAuServeur(byte[] octets) {
        try {
            URL url = new URL(ADRESSE_SERVEUR);
            HttpURLConnection connexion = (HttpURLConnection) url.openConnection();
            connexion.setRequestMethod("POST");
            connexion.setDoOutput(true);
            connexion.setConnectTimeout(70000);
            connexion.setReadTimeout(90000);
            connexion.setRequestProperty("Content-Type", "image/jpeg");
            connexion.setFixedLengthStreamingMode(octets.length);

            OutputStream sortie = connexion.getOutputStream();
            sortie.write(octets);
            sortie.close();

            final int code = connexion.getResponseCode();
            String texte = "";
            if (code == 200) {
                BufferedReader lecteur = new BufferedReader(
                        new InputStreamReader(connexion.getInputStream()));
                StringBuilder sb = new StringBuilder();
                String ligne;
                while ((ligne = lecteur.readLine()) != null) {
                    sb.append(ligne);
                }
                lecteur.close();
                JSONObject json = new JSONObject(sb.toString());
                texte = "Resultat : " + json.getString("nom")
                        + " (score " + json.getDouble("score") + ")";
            }
            connexion.disconnect();

            final String resultat = texte;
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    if (code == 200) {
                        texteResultat.setText(resultat);
                    } else {
                        Toast.makeText(MainActivity.this, "Serveur : erreur " + code,
                                Toast.LENGTH_LONG).show();
                    }
                }
            });
        } catch (Exception e) {
            e.printStackTrace();
            final String message = e.toString();
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    Toast.makeText(MainActivity.this, "Envoi impossible : " + message,
                            Toast.LENGTH_LONG).show();
                }
            });
        }
    }

    // ---------- Fermeture ----------
    private void fermerCamera() {
        if (session != null) {
            session.close();
            session = null;
        }
        if (cameraDevice != null) {
            cameraDevice.close();
            cameraDevice = null;
        }
        if (imageReader != null) {
            imageReader.close();
            imageReader = null;
        }
    }

    // ---------- Reponse a la demande de permission ----------
    @Override
    public void onRequestPermissionsResult(int requestCode, @NonNull String[] permissions,
                                           @NonNull int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == CODE_PERMISSION && grantResults.length > 0
                && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
            if (textureView.isAvailable()) {
                ouvrirCamera();
            }
        } else {
            Toast.makeText(this, "Permission camera refusee", Toast.LENGTH_LONG).show();
        }
    }
}