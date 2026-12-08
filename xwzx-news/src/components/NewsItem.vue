<template>
  <div class="news-item" @click="goToDetail">
    <div class="news-content">
      <h3 class="news-title" v-html="highlightTitle"></h3>
      <p class="news-desc">{{ news.description }}</p>
      <div class="news-info">
        <span>{{ news.author }}</span>
        <span>{{ news.publishTime }}</span>
        <span>{{ news.views }} 阅读</span>
      </div>
    </div>
    <div class="news-image">
      <img :src="resolveImage(news)" :alt="news.title" @error="onImgError">
    </div>
  </div>
</template>

<script setup>
import { defineProps, computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  news: {
    type: Object,
    required: true
  },
  // 搜索页传入关键词，用于标题高亮
  keyword: {
    type: String,
    default: ''
  }
})

const router = useRouter()

// 先转义再包高亮标签，避免标题里的尖括号被当成 HTML
const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[c]))

const highlightTitle = computed(() => {
  const safe = escapeHtml(props.news.title || '')
  const kw = (props.keyword || '').trim()
  if (!kw) return safe
  const pattern = escapeHtml(kw).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  return safe.replace(new RegExp(pattern, 'gi'), (m) => `<em class="hl">${m}</em>`)
})

// 后端 image 已是 /covers/xxx.jpg 的站内路径时直接用；
// 老数据里如果还是外链（http 开头）也照常显示，空值则退回分类默认图
const resolveImage = (item) => {
  if (item.image) return item.image
  return '/covers/culture-1.jpg'
}

// 图裂时隐藏，避免出现破损图标
const onImgError = (e) => {
  e.target.style.visibility = 'hidden'
}

const goToDetail = () => {
  router.push(`/news/detail/${props.news.id}`)
}
</script>

<style scoped>
.news-item {
  display: flex;
  padding: 12px 16px;
  border-bottom: 1px solid #f2f2f2;
  background-color: #fff;
}

.news-content {
  flex: 1;
  margin-right: 12px;
  overflow: hidden;
}

.news-title {
  font-size: 16px;
  font-weight: 500;
  margin: 0 0 8px;
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.news-desc {
  font-size: 14px;
  color: #666;
  margin: 0 0 8px;
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.news-info {
  font-size: 12px;
  color: #999;
  display: flex;
}

.news-info span {
  margin-right: 10px;
}

.news-image {
  width: 110px;
  height: 80px;
  flex-shrink: 0;
}

.news-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: 4px;
}

/* 搜索关键词高亮 */
.news-title :deep(.hl) {
  font-style: normal;
  color: #ee0a24;
}
</style>