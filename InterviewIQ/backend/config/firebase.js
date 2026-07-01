const admin = require('firebase-admin');

// We expect a serviceAccountKey.json file or env variables for the admin SDK
// For security, it's best to use env vars in production.
// You must download the Service Account JSON from Firebase Console -> Project Settings -> Service Accounts
// and save it as backend/serviceAccountKey.json

try {
  const serviceAccount = require('../serviceAccountKey.json');
  admin.initializeApp({
    credential: admin.credential.cert(serviceAccount)
  });
  console.log("✅ Firebase Admin initialized.");
} catch (error) {
  console.warn("⚠️ Firebase Admin SDK not initialized: serviceAccountKey.json missing.");
}

module.exports = admin;
