import { Controller, Post, Body, Inject } from '@midwayjs/core';
import { MilvusService } from '../service/milvus.service';

@Controller('/api/recommend')
export class RecommendController {
  @Inject()
  milvusService: MilvusService;

  /**
   * 基于 ROI 推荐
   * 
   * 请求示例：
   * {
   *   "userPreferenceVector": [0.1, 0.2, ...], // 512 或 768 维向量
   *   "roiType": 1,  // 1=leg, 2=chest, 3=hip, 4=torso
   *   "topK": 20
   * }
   */
  @Post('/by-roi')
  async recommendByROI(
    @Body() body: {
      userPreferenceVector: number[];
      roiType?: number;
      topK?: number;
    }
  ) {
    const results = await this.milvusService.recommendByROI(
      body.userPreferenceVector,
      body.roiType,
      body.topK || 20
    );

    return {
      success: true,
      data: results,
    };
  }

  /**
   * 基于全局特征推荐
   * 
   * 请求示例：
   * {
   *   "embedding": [0.1, 0.2, ...], // 512 维向量
   *   "topK": 20
   * }
   */
  @Post('/by-global')
  async recommendByGlobal(
    @Body() body: {
      embedding: number[];
      topK?: number;
    }
  ) {
    const results = await this.milvusService.recommendByGlobal(
      body.embedding,
      body.topK || 20
    );

    return {
      success: true,
      data: results,
    };
  }

  /**
   * 通用向量搜索接口
   * 
   * 请求示例：
   * {
   *   "collection_name": "visual_body_roi",
   *   "embedding": [0.1, 0.2, ...],
   *   "top_k": 10,
   *   "expr": "roi_type == 1"
   * }
   */
  @Post('/search')
  async search(
    @Body() body: {
      collection_name: string;
      embedding: number[];
      top_k?: number;
      expr?: string;
    }
  ) {
    const results = await this.milvusService.search({
      collection_name: body.collection_name,
      embedding: body.embedding,
      top_k: body.top_k || 10,
      expr: body.expr,
    });

    return {
      success: true,
      data: results,
    };
  }
}
