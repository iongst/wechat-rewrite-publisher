<template>
  <el-dialog
    v-model="visible"
    title="裁剪图片"
    width="700px"
    :close-on-click-modal="false"
    @open="initCropper"
    @closed="destroyCropper"
  >
    <div class="crop-container">
      <img ref="imgRef" :src="imageUrl" style="max-width: 100%" />
    </div>

    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="confirming" @click="handleConfirm">
        确认裁剪
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch, nextTick } from 'vue'
import Cropper from 'cropperjs'
import 'cropperjs/dist/cropper.css'

const props = defineProps({
  modelValue: Boolean,
  imageUrl: String,
})
const emit = defineEmits(['update:modelValue', 'confirm'])

const visible = ref(props.modelValue)
const imgRef = ref(null)
const confirming = ref(false)
let cropper = null

watch(() => props.modelValue, (v) => { visible.value = v })
watch(visible, (v) => emit('update:modelValue', v))

async function initCropper() {
  await nextTick()
  if (!imgRef.value) return
  cropper = new Cropper(imgRef.value, {
    viewMode: 1,
    dragMode: 'move',
    autoCropArea: 0.8,
    responsive: true,
  })
}

function destroyCropper() {
  if (cropper) {
    cropper.destroy()
    cropper = null
  }
}

async function handleConfirm() {
  if (!cropper) return
  confirming.value = true
  try {
    const canvas = cropper.getCroppedCanvas({ maxWidth: 2048, maxHeight: 2048 })
    const dataUrl = canvas.toDataURL('image/jpeg', 0.92)
    emit('confirm', dataUrl)
    visible.value = false
  } finally {
    confirming.value = false
  }
}
</script>

<style scoped>
.crop-container {
  max-height: 480px;
  overflow: hidden;
  background: #000;
}
</style>
