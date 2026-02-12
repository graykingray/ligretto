import Keycloak from "keycloak-js";

export const authConfig = {
  keycloakUrl: import.meta.env.VITE_LIGRETTO_KEYCLOAK_URL,
  keycloakRealm: import.meta.env.VITE_LIGRETTO_KEYCLOAK_REALM,
  keycloakClientId: import.meta.env.VITE_LIGRETTO_KEYCLOAK_CLIENT_ID,
  gatewayUrl: import.meta.env.VITE_LIGRETTO_GATEWAY_URL,
};

const getKeycloakBaseUrl = () => authConfig.gatewayUrl || authConfig.keycloakUrl;
const hasAuthConfig = () =>
  Boolean(getKeycloakBaseUrl() && authConfig.keycloakRealm && authConfig.keycloakClientId);

let keycloak = null;

const persistToken = () => {
  if (!keycloak?.token) return;
  localStorage.setItem("ligretto_token", keycloak.token);
};

const persistDisplayName = () => {
  const claims = keycloak?.tokenParsed || {};
  const displayName =
    claims.preferred_username ||
    claims.name ||
    [claims.given_name, claims.family_name].filter(Boolean).join(" ") ||
    claims.email ||
    "";
  if (typeof displayName === "string" && displayName.trim()) {
    localStorage.setItem("ligretto_name", displayName.trim());
  }
};

export const initKeycloak = (onAuthenticatedCallback) => {
  if (!hasAuthConfig()) {
    localStorage.removeItem("ligretto_token");
    onAuthenticatedCallback();
    return;
  }

  keycloak = new Keycloak({
    url: `${getKeycloakBaseUrl()}/auth`,
    realm: authConfig.keycloakRealm,
    clientId: authConfig.keycloakClientId,
  });

  keycloak
    .init({
      onLoad: "login-required",
      pkceMethod: "S256",
      checkLoginIframe: false,
      redirectUri: window.location.origin + "/ligretto/",
    })
    .then((authenticated) => {
      if (authenticated) {
        window.keycloak = keycloak;
        persistToken();
        persistDisplayName();
        setInterval(() => {
          keycloak
            .updateToken(30)
            .then((refreshed) => {
              if (refreshed) {
                persistToken();
                persistDisplayName();
              }
            })
            .catch(() => {
              keycloak.login();
            });
        }, 10000);
        onAuthenticatedCallback();
      } else {
        keycloak.login();
      }
    })
    .catch((err) => {
      console.error("Keycloak Init Fehler:", err);
      onAuthenticatedCallback();
    });
};

export default keycloak;
