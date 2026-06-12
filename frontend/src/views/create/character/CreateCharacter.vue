<script setup>
import Photo from "@/views/create/character/components/Photo.vue";
import Name from "@/views/create/character/components/Name.vue";
import Profile from "@/views/create/character/components/Profile.vue";
import BackgroundImage from "@/views/create/character/components/BackgroundImage.vue";
import {onMounted, ref, useTemplateRef} from "vue";
import {base64ToFile} from "@/js/utils/base64_to_file.js";
import api from "@/js/http/api.js";
import {useRouter} from "vue-router";
import {useUserStore} from "@/stores/user.js";
import Voice from "@/views/create/character/components/Voice.vue";

const user = useUserStore()
const router = useRouter()

const photoRef = useTemplateRef('photo-ref')
const nameRef = useTemplateRef('name-ref')
const voiceRef = useTemplateRef('voice-ref')
const profileRef = useTemplateRef('profile-ref')
const backgroundImageRef = useTemplateRef('background-image-ref')
const errorMessage = ref('')

const voices = ref([])
const curVoiceId = ref(null)

onMounted(async () => {
  try {
    const res = await api.get('/api/create/character/voice/get_list/', {})
    const data = res.data
    if (data.result === 'success') {
      voices.value = data.voices
      if (data.voices.length > 0) {
        curVoiceId.value = data.voices[0].id
      }
    }
  } catch (err) {
    console.error(err)
  }
})


async function handleCreate() {
  const photo = photoRef.value.myPhoto
  const name = nameRef.value.myName?.trim()
  const voice = voiceRef.value.myVoice
  const profile = profileRef.value.myProfile?.trim()
  const backgroundImage = backgroundImageRef.value.myBackgroundImage

  errorMessage.value = ''
  if (!photo) {
    errorMessage.value = '头像不能为空'
  } else if (!name) {
    errorMessage.value = '名字不能为空'
  } else if (!voice) {
    errorMessage.value = '音色不能为空'
  } else if (!profile) {
    errorMessage.value = '角色介绍不能为空'
  } else if (!backgroundImage) {
    errorMessage.value = '聊天背景不能为空'
  } else {
    const formData = new FormData()
    formData.append('name', name)
    formData.append('voice_id', voice)
    formData.append('profile', profile)
    formData.append('photo', base64ToFile(photo, 'photo.png'))
    formData.append('background_image', base64ToFile(backgroundImage, 'background_image.png'))

    try {
      const res = await api.post('/api/create/character/create/', formData)
      const data = res.data
      if (data.result === 'success') {
        await router.push({
          name: 'user-space-index',
          params: {
            user_id: user.id,
          }
        })
      } else {
        errorMessage.value = data.result
      }
    } catch (err) {

    }
  }
}
</script>

<template>
  <div class="flex justify-center py-8 px-4">
    <div class="glass-card rounded-3xl w-full max-w-2xl mt-8 fade-in">
      <div class="card-body p-8">
        <div class="text-center mb-8">
          <h3 class="text-2xl font-bold gradient-text mb-2">创建你的虚拟角色</h3>
          <p class="text-gray-500">打造专属于你的 AI 伙伴</p>
        </div>
        <div class="space-y-6">
          <div class="p-4 bg-white/30 rounded-2xl">
            <Photo ref="photo-ref" />
          </div>
          <div class="p-4 bg-white/30 rounded-2xl">
            <Name ref="name-ref" />
          </div>
          <div class="p-4 bg-white/30 rounded-2xl">
            <Voice ref="voice-ref" :voices="voices" :curVoiceId="curVoiceId" />
          </div>
          <div class="p-4 bg-white/30 rounded-2xl">
            <Profile ref="profile-ref" />
          </div>
          <div class="p-4 bg-white/30 rounded-2xl">
            <BackgroundImage ref="background-image-ref" />
          </div>
        </div>

        <p v-if="errorMessage" class="text-sm text-red-500 bg-red-50 p-4 rounded-xl mt-6">{{ errorMessage }}</p>

        <div class="flex justify-center mt-8">
          <button @click="handleCreate" class="btn btn-gradient w-full max-w-xs rounded-xl py-6 text-lg font-medium hover-lift">创建角色</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>

</style>
