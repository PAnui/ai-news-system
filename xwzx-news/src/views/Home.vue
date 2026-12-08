<template>
  <div class="home">
    <van-nav-bar :title="$t('home.title')" fixed>
      <template #right>
        <van-icon name="search" size="20" @click="goSearch" />
      </template>
    </van-nav-bar>
    
    <!-- 更多选项独立div -->
    <div class="more-options" v-show="!newsStore.activeTag">
      <div class="more-tab" @click="goToCategory">
        {{ $t('home.more') }} <van-icon name="arrow" />
      </div>
    </div>
    
    <!-- 标签筛选：单行入口，点开折叠面板 -->
    <div class="filter-bar">
      <div class="filter-trigger" @click="tagPanelOpen = !tagPanelOpen">
        <van-icon name="filter-o" />
        <span>{{ newsStore.activeTag ? '标签：' + newsStore.activeTag : '标签筛选' }}</span>
        <van-icon :name="tagPanelOpen ? 'arrow-up' : 'arrow-down'" />
      </div>
      <span v-if="newsStore.activeTag" class="filter-clear" @click="selectTag('')">
        <van-icon name="cross" /> 清除
      </span>
    </div>

    <div v-if="tagPanelOpen" class="filter-mask" @click="tagPanelOpen = false"></div>
    <div v-if="tagPanelOpen" class="filter-panel">
      <div class="filter-panel-title">按标签筛选</div>
      <div class="filter-tags">
        <span
          :class="['tag-chip', { active: !newsStore.activeTag }]"
          @click="selectTag('')"
        >全部</span>
        <span
          v-for="t in TAGS"
          :key="t"
          :class="['tag-chip', { active: newsStore.activeTag === t }]"
          @click="selectTag(t)"
        >{{ t }}</span>
      </div>
    </div>

    <div class="category-tabs" :class="{ 'hide-tab-header': !!newsStore.activeTag }">
      <van-tabs v-model:active="activeTab" sticky swipeable animated>
        <van-tab 
          v-for="(category, index) in displayCategories" 
          :key="category.id" 
          :title="getCategoryTranslation(category.name)"
          @click="newsStore.changeCategory(category.id)"
        >
          <van-pull-refresh v-model="newsStore.refreshing" @refresh="onRefresh">
            <van-list
              v-model:loading="newsStore.loading"
              :finished="newsStore.finished"
              :finished-text="$t('home.noMore')"
              @load="onLoad"
            >
              <news-item 
                v-for="item in newsStore.newsList" 
                :key="item.id" 
                :news="item" 
              />
            </van-list>
          </van-pull-refresh>
        </van-tab>
      </van-tabs>
    </div>
    
    <tab-bar />
  </div>
</template>

<script setup>
import { ref, onMounted, watch, computed, onBeforeUnmount } from 'vue'
import { useNewsStore, TAGS } from '../store/modules/news'
import { useRouter, useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import NewsItem from '../components/NewsItem.vue'
import TabBar from '../components/TabBar.vue'

const newsStore = useNewsStore()
const router = useRouter()
const route = useRoute()
const { t } = useI18n()
const activeTab = ref(0)
const tabsTop = ref(0)
const tagPanelOpen = ref(false)

// 计算属性：显示的分类（只显示非"更多"分类）
const displayCategories = computed(() => {
  // 获取所有非"更多"分类
  return newsStore.categories.filter(category => category.name !== '更多');
})

onMounted(async () => {
  // 先拿分类，再按路由定位 tab，最后加载列表，避免 tab 与列表不一致
  await newsStore.getCategories()

  const queryCategoryId = parseInt(route.query.categoryId)
  if (queryCategoryId) {
    const index = displayCategories.value.findIndex(c => c.id === queryCategoryId)
    if (index > -1) {
      activeTab.value = index
      newsStore.currentCategory = queryCategoryId
    }
  }

  newsStore.getNewsList(true)

  setTimeout(updateTabsPosition, 300)
  window.addEventListener('scroll', handleScroll)
})

// 获取分类名称的翻译
const getCategoryTranslation = (categoryName) => {
  const categoryMap = {
    '头条': 'headline',
    '社会': 'society',
    '国内': 'domestic',
    '国际': 'international',
    '娱乐': 'entertainment',
    '体育': 'sports',
    '军事': 'military',
    '科技': 'technology',
    '财经': 'finance',
    '更多': 'more'
  };
  
  const key = categoryMap[categoryName];
  return key ? t(`home.categories.${key}`) : categoryName;
}
    

// 切换标签筛选（空串=取消）
const selectTag = (tag) => {
  tagPanelOpen.value = false
  newsStore.changeTag(tag)
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

// 跳转到分类页面
const goToCategory = () => {
  router.push('/category')
}

// 进入搜索页
const goSearch = () => {
  router.push('/search')
}

// 获取分类导航栏的位置并设置滚动监听
const updateTabsPosition = () => {
  const tabsElement = document.querySelector('.van-tabs__wrap')
  if (tabsElement) {
    tabsTop.value = tabsElement.getBoundingClientRect().top
  }
}

// 滚动事件处理
const handleScroll = () => {
  updateTabsPosition()
}

// 组件销毁前移除事件监听
onBeforeUnmount(() => {
  window.removeEventListener('scroll', handleScroll)
})

// 监听分类变化：用 displayCategories 对齐索引（categories 里多了「更多」）
watch(activeTab, (newVal) => {
  const category = displayCategories.value[newVal]
  if (category) newsStore.changeCategory(category.id)
})

// 下拉刷新
const onRefresh = () => {
  newsStore.getNewsList(true)
}

// 上拉加载更多
const onLoad = () => {
  newsStore.getNewsList()
}
</script>

<style scoped>
.home {
  padding-top: 46px;
  padding-bottom: 50px;
  background-color: #f7f8fa;
  min-height: 100vh;
}

.category-tabs {
  margin-bottom: 10px;
  position: relative;
}

/* 标签筛选模式下隐藏分类 tab 头，避免两个筛选维度同时高亮造成误解 */
.hide-tab-header :deep(.van-tabs__wrap) {
  display: none;
}

.filter-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 40px;
  padding: 0 12px;
  background-color: #fff;
  border-bottom: 1px solid #f2f3f5;
}

.filter-trigger {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  color: #323233;
  cursor: pointer;
}

.filter-clear {
  display: flex;
  align-items: center;
  gap: 2px;
  font-size: 13px;
  color: #969799;
  cursor: pointer;
}

.filter-mask {
  position: fixed;
  inset: 0;
  background-color: rgba(0, 0, 0, 0.25);
  z-index: 1100;
}

.filter-panel {
  position: fixed;
  top: 86px;
  left: 0;
  right: 0;
  padding: 10px 12px 14px;
  background-color: #fff;
  border-radius: 0 0 10px 10px;
  box-shadow: 0 4px 10px rgba(0, 0, 0, 0.08);
  z-index: 1101;
}

.filter-panel-title {
  margin-bottom: 8px;
  font-size: 13px;
  color: #969799;
}

.filter-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tag-chip {
  padding: 4px 12px;
  font-size: 13px;
  color: #646566;
  background-color: #f7f8fa;
  border-radius: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.tag-chip.active {
  color: #fff;
  background-color: #1989fa;
  font-weight: 500;
}

:deep(.van-tabs__wrap) {
  background-color: #fff;
}

:deep(.van-tab) {
  font-size: 14px;
}

:deep(.van-tab--active) {
  font-weight: bold;
  color: #1989fa;
}

.more-options {
  position: fixed;
  right: 0;
  background-color: #fff;
  padding: 0;
  border-radius: 4px 0 0 4px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  z-index: 1000;
  /* 通过计算属性动态设置top */
  top: v-bind('tabsTop + "px"');
  height: 44px; /* 与van-tabs__wrap高度一致 */
  display: flex;
  align-items: center;
  justify-content: center;
}

/* 桌面端：贴到 750px 容器的右边缘，而不是屏幕最右 */
@media screen and (min-width: 751px) {
  .more-options {
    right: calc((100vw - 750px) / 2);
  }
}

.more-tab {
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: #1989fa;
  font-weight: bold;
  height: 100%;
  padding: 0 10px;
}

.dropdown-menu {
  position: absolute;
  right: 15px;
  top: 40px;
  min-width: 100px;
  background-color: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
  border-radius: 4px;
  z-index: 999;
}

.dropdown-item {
  padding: 10px 15px;
  text-align: center;
  border-bottom: 1px solid #f5f5f5;
}

.dropdown-item:last-child {
  border-bottom: none;
}

.dropdown-item:hover {
  background-color: #f5f5f5;
}
</style>