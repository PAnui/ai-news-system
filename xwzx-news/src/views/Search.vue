<template>
  <div class="search-page">
    <van-nav-bar title="搜索" left-arrow fixed @click-left="goBack" />

    <div class="search-bar">
      <van-search
        v-model="keyword"
        placeholder="搜索新闻标题"
        shape="round"
        autofocus
        @search="doSearch"
        @clear="onClear"
      />
    </div>

    <div class="result-summary" v-if="searched">
      共找到 <b>{{ total }}</b> 条与「{{ keywordUsed }}」相关的新闻
    </div>

    <van-list
      v-if="searched"
      v-model:loading="loading"
      :finished="finished"
      :finished-text="list.length ? '没有更多了' : ''"
      @load="onLoad"
    >
      <news-item
        v-for="item in list"
        :key="item.id"
        :news="item"
        :keyword="keywordUsed"
      />
    </van-list>

    <van-empty
      v-if="searched && !loading && list.length === 0"
      description="没有搜到相关新闻，换个词试试"
    />

    <div class="hot-tags" v-if="!searched">
      <div class="hot-title">大家都在搜</div>
      <div class="hot-list">
        <span v-for="w in hotWords" :key="w" class="hot-chip" @click="quickSearch(w)">{{ w }}</span>
      </div>
    </div>

    <tab-bar />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import axios from 'axios'
import { apiConfig } from '../config/api'
import NewsItem from '../components/NewsItem.vue'
import TabBar from '../components/TabBar.vue'

const router = useRouter()
const route = useRoute()

const keyword = ref('')
const keywordUsed = ref('')
const list = ref([])
const total = ref(0)
const loading = ref(false)
const finished = ref(false)
const searched = ref(false)

const hotWords = ['量子计算', '新能源汽车', '人工智能', '春运', '两会', '奥运']

const goBack = () => router.back()

const doSearch = (val) => {
  const kw = (val || keyword.value || '').trim()
  if (!kw) return
  keyword.value = kw
  keywordUsed.value = kw
  list.value = []
  finished.value = false
  searched.value = true
  loading.value = true
  fetchPage(1)
}

const quickSearch = (w) => {
  keyword.value = w
  doSearch(w)
}

const onClear = () => {
  keyword.value = ''
  keywordUsed.value = ''
  list.value = []
  total.value = 0
  searched.value = false
  finished.value = false
}

const onLoad = () => {
  if (!keywordUsed.value) return
  fetchPage(Math.ceil(list.value.length / 10) + 1)
}

const fetchPage = async (page) => {
  loading.value = true
  try {
    const { data } = await axios.get(`${apiConfig.baseURL}/api/news/search`, {
      params: { keyword: keywordUsed.value, page, pageSize: 10 }
    })
    if (data.code === 200) {
      const rows = data.data.list || []
      list.value = page === 1 ? rows : [...list.value, ...rows]
      total.value = data.data.total || 0
      finished.value = !data.data.hasMore
    }
  } catch (e) {
    console.error('搜索失败:', e)
    finished.value = true
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  const kw = (route.query.keyword || '').toString().trim()
  if (kw) {
    keyword.value = kw
    doSearch(kw)
  }
})
</script>

<style scoped>
.search-page {
  padding-top: 46px;
  padding-bottom: 50px;
  min-height: 100vh;
  background-color: #fff;
}

.search-bar {
  background-color: #fff;
  border-bottom: 1px solid #f2f3f5;
}

.result-summary {
  padding: 10px 16px;
  font-size: 13px;
  color: #969799;
  background-color: #fff;
}

.result-summary b {
  color: #323233;
}

.hot-tags {
  padding: 20px 16px;
}

.hot-title {
  margin-bottom: 12px;
  font-size: 14px;
  color: #646566;
}

.hot-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.hot-chip {
  padding: 6px 14px;
  font-size: 13px;
  color: #323233;
  background-color: #f7f8fa;
  border-radius: 14px;
  cursor: pointer;
}
</style>