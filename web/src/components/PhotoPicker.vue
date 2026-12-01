<script setup>
import { ref } from 'vue'
import Thumb from './Thumb.vue'
import { photoStore, shrink, newId } from '../photos.js'
import { toast } from '../state.js'
const props = defineProps({ modelValue: Array, max: { type: Number, default: 20 }, label: { type: String, default: '사진 추가' } })
const emit = defineEmits(['update:modelValue', 'added'])
const input = ref(null)
const busy = ref(false)
async function onFiles(e) {
  const files = [...(e.target.files || [])]
  e.target.value = ''
  const room = props.max - props.modelValue.length
  if (files.length > room) toast(`사진은 ${props.max}장까지만 봐요. 앞의 ${room}장만 쓸게요.`)
  busy.value = true
  const ids = [...props.modelValue]
  const names = []
  for (const f of files.slice(0, Math.max(0, room))) {
    try {
      const data = await shrink(f)
      const id = newId()
      await photoStore.put(id, data)
      ids.push(id)
      names.push(f.name)
    } catch { toast('읽지 못한 사진이 있어요. JPG·PNG로 다시 골라 주세요.') }
  }
  busy.value = false
  emit('update:modelValue', ids)
  emit('added', names)
}
function remove(i) {
  const ids = [...props.modelValue]
  ids.splice(i, 1)
  emit('update:modelValue', ids)
}
</script>
<template>
  <div class="photos">
    <div v-for="(id, i) in modelValue" :key="id" class="photo">
      <Thumb :id="id" />
      <span class="n num">{{ i + 1 }}</span>
      <button class="x" type="button" :aria-label="`${i + 1}번 사진 빼기`" @click="remove(i)"><span class="ms">close</span></button>
    </div>
    <button v-if="modelValue.length < max" class="add-photo" type="button" :disabled="busy" @click="input.click()">
      <span v-if="busy" class="spin"></span><span v-else class="ms">photo_camera</span>{{ busy ? '줄이는 중' : label }}
    </button>
    <input ref="input" type="file" accept="image/*" multiple hidden @change="onFiles">
  </div>
</template>
