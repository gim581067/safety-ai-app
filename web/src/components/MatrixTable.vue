<script setup>
import { computed } from 'vue'
import { ui } from '../state.js'
import { level } from '../hazard.js'
const props = defineProps({ state: String, severity: String })
const m = computed(() => ui.meta)
</script>
<template>
  <table v-if="m" class="matrix">
    <thead><tr><th scope="col">안전조치 \ 다치면</th><th v-for="s in m.severities" :key="s" scope="col">{{ s }}</th></tr></thead>
    <tbody>
      <tr v-for="st in m.safetyStates" :key="st">
        <td>{{ st }}</td>
        <td v-for="s in m.severities" :key="s" :class="{ cur: st === props.state && s === props.severity }">
          <span class="risk nodot" :class="level(m.matrix[st][s]).cls">{{ level(m.matrix[st][s]).label }}</span>
        </td>
      </tr>
    </tbody>
  </table>
</template>
