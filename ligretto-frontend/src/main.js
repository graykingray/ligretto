import { createApp } from "vue";
import "./style.css";
import App from "./App.vue";
import { initKeycloak } from "./auth";

initKeycloak(() => {
  createApp(App).mount("#app");
});
