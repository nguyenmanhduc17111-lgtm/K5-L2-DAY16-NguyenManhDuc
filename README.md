# Day 16 · Đề B · Tìm tình huống hiếm từ mô tả: người che ô đi dưới mưa

**Nhóm:** 153 · **Tình huống:** người che ô đi ngoài trời dưới mưa · **Kho:** COCO val2017 (5.000 ảnh) · **Đơn vị:** ảnh · **K = 20**

| Tệp | Nội dung |
| --- | --- |
| `submission.json` | Cấu hình thử nghiệm (protocol) |
| `notebooks/kaggle_o_duoi_mua.ipynb` | Chạy đối chứng, đề xuất và 2 cách bổ sung → `evidence/*_topk.csv`, `evidence/run_info.json` |
| `scripts/build_evidence.py` | Kiểm mù, gộp kết quả 2 người kiểm, ghi `selected.csv`, `bonus.csv`, `data_manifest.csv`, tính precision@K |
| `evidence/review_blind.html` | Trang kiểm mù (tạo bằng lệnh `init`) |
| `evidence/review.csv` | Kết quả kiểm từng ảnh (sau phân xử) |
| `evidence/selected.csv` | Bảng minh chứng theo mẫu (đối chứng và đề xuất) |
| `evidence/bonus.csv` | Minh chứng thử thách bổ sung |
| `data_manifest.csv` | Nguồn, link và giấy phép từng ảnh |
| `evidence/extra_xe_may/` | Thử nghiệm phụ "xe máy có 2 người ngồi" (tham khảo, xem cuối mục Phân tích lỗi) |
| `evidence/extra_xe_may/kaggle_xe_may.ipynb` | Notebook Kaggle của ca xe máy, đã chạy và có sẵn output |

> Số đếm và phiên bản thư viện lấy từ `evidence/run_info.json`; bảng kết quả do `python scripts/build_evidence.py finalize` in ra.

## Khung báo cáo nộp bài

### Vấn đề và nghiên cứu

**Câu hỏi:** Tìm theo tên lớp hoặc metadata có đủ không? Có tìm đúng được *quan hệ* giữa các đối tượng trong cảnh không? Tình huống của nhóm gồm hai phần:
- một **quan hệ**: người *đang cầm và che* một chiếc ô mở, khác với ô dựng trên bàn, ô bãi biển hay ô gập;
- một **điều kiện cảnh**: trời mưa.

Nhãn COCO có `umbrella` nhưng không có thông tin thời tiết. Ô che nắng và ô bãi biển cũng mang nhãn `umbrella`, nên nhãn lớp không phân biệt được trời mưa hay nắng.

**Phạm vi:** Ảnh tĩnh, ngoài trời. Ảnh tĩnh không phân biệt chắc "đang mưa" hay "vừa tạnh" (đúng lưu ý của đề), nên quy tắc xác minh chấp nhận dấu hiệu nhìn thấy được: hạt hoặc vệt mưa, mặt đường ướt, vũng nước, phản chiếu ánh sáng.

**Giả thuyết:**
- Đối chứng mạnh ở những ảnh có người viết caption nhắc tới mưa, nhưng lẫn ô che nắng và các ảnh caption nhắc "wet" hay "storm" mà không có mưa. Ngoài số ảnh có từ khóa, thứ tự theo `image_id` là tùy ý.
- CLIP đọc được cả "người cầm ô" lẫn "đường ướt, trời mưa" từ pixel nên precision@20 cao hơn hoặc ngang đối chứng, mà không cần caption. Trong dữ liệu thực tế chưa gán nhãn, caption không có sẵn.
- Theo rubric, điểm không phụ thuộc vào việc cách đề xuất có thắng hay không. Nếu giả thuyết sai, nhóm báo đúng kết quả.

**Tài liệu đã đọc:**
- [R06] Radford và cộng sự, 2021. *Learning Transferable Visual Models From Natural Language Supervision* (CLIP), arXiv:2103.00020. CLIP học đối chiếu ảnh và văn bản nên xếp hạng được ảnh theo câu mô tả tự do mà không cần huấn luyện (zero-shot). Bài báo gợi ý dùng mẫu câu "a photo of …" và lấy trung bình nhiều câu (prompt ensembling); nhóm dùng 4 câu và kiểm tác dụng bằng ablation. Nhóm dùng bản tái hiện open_clip, trọng số huấn luyện trên LAION-2B.
- [R07] Davidson và cộng sự, *RefAV*, CVPR 2026. Benchmark tìm tình huống bằng ngôn ngữ tự nhiên; mô hình vẫn khó xử lý quan hệ phức tạp. Đây là lý do nhóm phân tích lỗi riêng cho phần quan hệ và phần điều kiện.
- [R19]/[R25] Lin và cộng sự, 2014. *Microsoft COCO: Common Objects in Context*, arXiv:1405.0312, cùng điều khoản sử dụng COCO. Đây là nguồn cho nhãn, caption và giấy phép từng ảnh.

**Lý do chọn phương pháp:**
- Đề gợi ý "tìm kiếm từ metadata" làm cách đơn giản và "CLIP" làm cách theo mô tả.
- Hai cách bổ sung trả lời hai câu hỏi phụ: nhiều câu mô tả có giúp gì không (ablation), và kết hợp nhãn với CLIP có tốt hơn từng cách riêng không.

### Dữ liệu và quyền sử dụng

- **Nguồn:** COCO 2017 validation: 5.000 ảnh cùng `instances_val2017.json` và `captions_val2017.json`. Lấy qua bộ "awsaf49/coco-2017-dataset" trên Kaggle (bản sao của COCO), hoặc tải từ cocodataset.org. Ngày truy cập: 2026-11-30.
- **Lý do chọn:** COCO có sẵn nhãn `person`/`umbrella` và caption, nên dựng được cách đối chứng theo metadata. Đề B cũng gợi ý COCO.
- **Quyền:** Annotation COCO theo CC BY 4.0. Ảnh lấy từ Flickr, mỗi ảnh mang giấy phép riêng (các loại Creative Commons, "No known copyright restrictions" hoặc "United States Government Work"), và phải tuân theo điều khoản Flickr. `data_manifest.csv` ghi giấy phép của từng ảnh đã dùng, lấy từ `instances_val2017.json`.
  - Mục đích dùng: bài lab, phi thương mại.
  - Repo **không chứa ảnh** (`data/` nằm trong `.gitignore`), chỉ dẫn link `coco_url`, nên `share_allowed=no`.
  - Người kiểm quyền: Chu Việt Hùng, ngày 2026-11-30. Cả 38 ảnh đã dùng đều có giấy phép Creative Commons: 13 BY-NC-SA, 11 BY-NC-ND, 5 BY-NC, 4 BY, 3 BY-ND, 2 BY-SA. Tất cả cho phép dùng phi thương mại kèm ghi công, nên `rights_status=allowed`. Giấy phép từng ảnh lấy từ `instances_val2017.json` và lưu trong `evidence/image_licenses.json`. Repo không chỉnh sửa hay phân phối lại ảnh, nên các giấy phép ND (không cho tạo bản phái sinh) không bị vi phạm.
- **Mô hình:** Mã open_clip theo giấy phép MIT. Trọng số `laion2b_s34b_b79k` theo giấy phép MIT (model card của LAION). Nhóm không chỉnh sửa hay phân phối lại trọng số.
- **Chia tập:** Không huấn luyện, nên cả 5.000 ảnh là `pool`, chốt trước khi tìm. Các cách chạy trên cùng kho với cùng K.
- **Số đếm (từ `run_info.json`):** 146 ảnh có cả `person` và `umbrella`, trong đó 25 ảnh có caption chứa từ khóa mưa. Số ảnh khác nhau phải kiểm: 38 (gộp 4 danh sách, bỏ ảnh trùng; riêng đối chứng và đề xuất là 34 ảnh).
- **Nhóm cảnh:** COCO không có mã cảnh hay mã người chụp, nên `group_id=unknown` và mỗi ảnh được đếm là một đơn vị. Có thể có nhiều ảnh cùng một cơn mưa hay cùng một con phố.
- **Giới hạn:**
  - Slide gợi ý tập nhỏ 60–200 ảnh, còn nhóm dùng cả 5.000 ảnh val2017 để tình huống hiếm vẫn có đủ ca dương. Khối lượng kiểm thủ công vẫn nhỏ, chỉ 38 ảnh.
  - Chưa đo recall.
  - Ảnh Flickr thiên về ảnh chụp có chủ đích, khác với camera giám sát hay dashcam.

### Cài đặt và chạy lại

- **Môi trường:** Notebook chạy được trên Kaggle hoặc Colab, có GPU, `open_clip_torch==2.24.0`. Ca chính (ô dưới mưa) đã chạy trên **Google Colab**, GPU, torch 2.14.1+cu130, open_clip_torch 2.24.0 (ghi trong `evidence/run_info.json`). Ca phụ xe máy chạy trên **Kaggle** (xem cuối mục Phân tích lỗi).
- **Chạy lại:**
  1. Kaggle → *Add Input* "coco-2017-dataset" (awsaf49), bật GPU và Internet, rồi chạy `notebooks/kaggle_o_duoi_mua.ipynb` từ Ô 1 đến Ô 7.
  2. Tải `evidence_o_duoi_mua.zip` và giải nén vào `evidence/`.
  3. `python scripts/build_evidence.py init` tạo `evidence/review_blind.html`.
  4. Người kiểm A và B mở trang này, chấm độc lập, bấm "Tải CSV" và lưu thành `evidence/review_A.csv`, `evidence/review_B.csv`.
  5. `python scripts/build_evidence.py merge evidence/review_A.csv evidence/review_B.csv`, rồi người phân xử điền các dòng bất đồng trong `evidence/review.csv`.
  6. Đặt `instances_val2017.json` vào `data/coco/annotations/`, rồi chạy `python scripts/build_evidence.py finalize "<người kiểm quyền>"`.
- **Cấu hình:**
  - `K=20`.
  - Đối chứng: `REQUIRED_CATS=["person","umbrella"]`, `KEYWORDS=[rain, raining, rainy, rainstorm, drizzle, downpour, storm, wet]` (khớp nguyên từ), xếp theo `image_id`, tất định.
  - Đề xuất: `ViT-B-32` / `laion2b_s34b_b79k`, trung bình 4 câu ghi ở Ô 2, tất định.
  - Trang kiểm mù trộn ảnh với `BLIND_SEED=0`.
- **Bước chạy lại khi demo:** Sửa `QUERIES` ở Ô 2 (ví dụ chỉ để "a person holding an umbrella on a sunny beach") rồi chạy lại Ô 5. Đặc trưng ảnh đã có trong cache nên kết quả ra trong vài giây.

### Đối chứng và kết quả

- **Đối chứng:** Lấy 146 ảnh có cả nhãn `person` và `umbrella`. Xếp trước các ảnh có caption chứa từ khóa mưa (25 ảnh), rồi đến các ảnh còn lại theo `image_id`, lấy 20 ảnh đầu.
- **Đề xuất:** Xếp hạng cả 5.000 ảnh theo cosine giữa đặc trưng ảnh CLIP và trung bình 4 câu mô tả, lấy top 20.
- **Điều kiện so sánh:** Cùng kho, cùng K=20 và cùng quy tắc xác minh. Ảnh được kiểm mù: trộn ảnh của cả 4 danh sách, ẩn phương pháp, thứ hạng và caption. Ảnh có trong nhiều danh sách chỉ kiểm một lần.
- **Đơn vị đếm:** ảnh.

| Cách | Đúng / K | precision@20 |
| --- | --- | --- |
| Đối chứng: nhãn person+umbrella, ưu tiên caption có từ khóa mưa | 16/20 | **80%** |
| Đề xuất: CLIP, 4 câu mô tả | 10/20 | **50%** |

- Chênh lệch: **−30 điểm phần trăm**. Cách đề xuất thấp hơn đối chứng; giả thuyết ban đầu bị bác bỏ.
- Trong 10 ảnh top đầu: đối chứng đúng 9/10, CLIP đúng 5/10.
- Cả 20 ảnh của đối chứng đều thuộc nhóm có caption chứa từ khóa mưa (25 ảnh), nên thực chất đây là **tìm theo caption do người viết**.
- 10 ảnh đúng của CLIP có 6 ảnh trùng với top-20 của đối chứng và 4 ảnh không có trong đó (`coco-230993`, `coco-575243`, `coco-530854`, `coco-537506`). Gộp cả hai cách được 20 ảnh đúng khác nhau.
- Có 38 ảnh khác nhau đã kiểm; 6 ảnh có trong cả top-20 của đối chứng và đề xuất. Top-20 của đề xuất trùng 14 ảnh với CLIP 1 câu và 18 ảnh với cách kết hợp.
- Hai người kiểm (A, B) chấm độc lập và đồng ý ở 37/38 ảnh. Ảnh còn lại, `coco-288042` (A: Sai, B: Đúng), do TV5 phân xử là **Sai** vì không thấy dấu hiệu mưa.
- Nhóm cảnh chưa xác định.
- Bằng chứng: `evidence/selected.csv`, `evidence/review.csv`, `data_manifest.csv`.

### Phân tích lỗi và bước tiếp theo

Phân loại mỗi ảnh sai theo **phần nào của tình huống bị sai**:

| Phương pháp | Sai quan hệ (ô không ai cầm/che, ô gập) | Sai điều kiện (không mưa: nắng, khô, trong nhà) | Sai cả hai |
| --- | --- | --- | --- |
| Đối chứng (4 ảnh sai) | 0 | 4 | 0 |
| CLIP (10 ảnh sai) | 1 | 8 | 1 |

**Ca sai minh họa:**
- **Đối chứng:** Cả 4 ảnh sai đều sai **điều kiện mưa**: có người cầm ô nhưng trời khô. Ví dụ hạng 10 `coco-253742` ([ảnh](http://images.cocodataset.org/val2017/000000253742.jpg)); caption đầu tiên chỉ tả "a woman standing next to a herd of animals", nhưng một caption khác có từ khóa mưa nên ảnh vẫn được xếp lên. Từ khóa trong caption không bảo đảm ảnh thực sự có mưa.
- **CLIP:** 8/10 ảnh sai là ảnh **trời khô** có người cầm ô. Ví dụ hạng 3 `coco-540466` ([ảnh](http://images.cocodataset.org/val2017/000000540466.jpg)) và hạng 6 `coco-360960` ([ảnh](http://images.cocodataset.org/val2017/000000360960.jpg)). CLIP nhận ra "người cầm ô" rất tốt nhưng gần như không phân biệt được ô che mưa với ô che nắng.
  - Hạng 19 `coco-144706` ([ảnh](http://images.cocodataset.org/val2017/000000144706.jpg)): trời mưa nhưng không ai cầm ô, sai quan hệ.
  - Hạng 13 `coco-540280` ([ảnh](http://images.cocodataset.org/val2017/000000540280.jpg)): trong nhà và không phải ô che, sai cả hai.
- **Trả lời câu hỏi nghiên cứu:** Với COCO, metadata **dạng caption do người viết** đủ tốt (80%) vì đã có người nhìn ảnh và ghi "rain". Riêng nhãn lớp `umbrella` thì không đủ, vì không mang thông tin mưa. CLIP tìm được quan hệ "người cầm ô" nhưng yếu ở điều kiện thời tiết, đúng như cảnh báo của [R07] rằng mô hình còn khó với tình huống ghép nhiều điều kiện.

**Giới hạn:**
- Từ khóa "wet" và "storm" có thể không liên quan đến mưa.
- Caption không có sẵn với dữ liệu thực tế chưa gán nhãn (camera, dashcam), nên đối chứng ở đây có lợi thế. Ngoài COCO, chỉ có cách đề xuất dùng được.
- K=20 nên mỗi ảnh thay đổi precision 5 điểm phần trăm. Mức chênh 30 điểm (6 ảnh) là rõ, nhưng mẫu vẫn nhỏ.
- CLIP so khớp toàn ảnh nên dễ nhầm ảnh u ám, ảnh có ô nhưng trời khô, hoặc ảnh mưa nhưng không có ô.
- Chưa đo recall.

**Bước tiếp theo:**
1. Kết hợp: lấy top-50 của CLIP rồi lọc tiếp bằng câu hỏi riêng về thời tiết ("rainy" so với "sunny"), vì lỗi chủ yếu nằm ở điều kiện mưa.
2. Hỏi VLM có/không trên top-50 ("Is someone holding an open umbrella? Is it raining?"), có người kiểm lại.
3. Thêm quy tắc không gian "hộp ô nằm trên đầu người" để loại ô bãi biển và ô dựng.
4. Đo recall bằng cách kiểm hết 146 ảnh có nhãn person+umbrella.

**Các ca đã thử trước khi chốt (tham khảo):**

- **Người đi xe đạp ban đêm:** Bỏ ca này. Trong 122 ảnh có `person`+`bicycle`, chỉ 4 ảnh có caption nhắc tới ban đêm, và CLIP chỉ tìm được khoảng 1/20 ảnh đúng. Ca quá hiếm nên không so sánh được hai cách. Kết quả còn trong lịch sử git (commit `c87634d`).
- **Xe máy có 2 người ngồi** (`evidence/extra_xe_may/`):
  - Cùng kho, cùng K=20. Đối chứng: nhãn `person`+`motorcycle` cộng từ khóa "two people/couple/passenger…". CLIP dùng 1 câu: "a photo of two people riding together on one motorcycle".
  - Chạy trên **Kaggle** (GPU, dataset awsaf49/coco-2017-dataset), torch 2.11.0+cu130, open_clip_torch 2.24.0. Notebook kèm output nằm ở `evidence/extra_xe_may/kaggle_xe_may.ipynb`. Kho có 128 ảnh `person`+`motorcycle`, 36 ảnh có caption chứa từ khóa.
  - Kết quả: đối chứng **7/20 (35%)**, CLIP **2/20 (10%)**.
  - Lỗi chính của CLIP là **đếm sai**: 7 ảnh chỉ có 1 người, 5 ảnh mỗi người một xe. CLIP còn ưu tiên xe máy lớn ở tiền cảnh, trong khi đối chứng bắt được xe chở 2 người nhỏ ở hậu cảnh nhờ nhãn COCO.
  - Từ khóa của đối chứng cũng khớp nhầm: "passengers" khớp với ảnh xe buýt, "a couple of vehicles" khớp với ảnh xe cộ.
  - *Giới hạn:* ca này chỉ có **một lượt kiểm chung** (Bách và Trinh cùng xem, không chấm độc lập nên không đo được độ đồng thuận), và trang kiểm **không mù** (hiện phương pháp, thứ hạng và caption). Vì vậy chỉ dùng làm tham khảo, không thay cho kết quả chính.
- **Nhận xét chung:** Cả ba ca cho cùng một quy luật. CLIP nhận ra *vật thể* (xe đạp, xe máy, ô) nhưng yếu ở *điều kiện cảnh* (đêm, mưa) và *số lượng hay quan hệ* (2 người trên **một** xe). Hướng sửa chung là dùng quy tắc không gian trên box COCO trước khi xếp hạng bằng CLIP, ví dụ "box ô nằm trên đầu người" hoặc "≥2 box người chồng lên một box xe máy". Đây chính là bước 3 ở trên.

### Demo và đóng góp

| Thành viên | Việc đã làm |
| --- | --- |
| Nguyễn Mạnh Đức (nhóm trưởng, TV1) · 2A202603153 | Chạy notebook ca chính trên Colab và ca phụ xe máy trên Kaggle, xử lý lỗi, demo bước chạy lại |
| Chu Việt Hùng (TV2) · 2A202603203 | Kiểm quyền dữ liệu, `data_manifest.csv`, mục Dữ liệu |
| Giang Nguyễn Xuân Bách (TV3) · 2A202603105 | Người kiểm A: chấm độc lập 38 ảnh ô dưới mưa trên trang kiểm mù (`evidence/review_A.csv`); cùng Ngọ Đức Trinh kiểm 35 ảnh ca phụ xe máy 2 người (`evidence/extra_xe_may/review.csv`) |
| Ngọ Đức Trinh (TV4) · 2A202603088 | Người kiểm B: chấm độc lập 38 ảnh ô dưới mưa trên trang kiểm mù (`evidence/review_B.csv`); cùng Giang Nguyễn Xuân Bách kiểm 35 ảnh ca phụ xe máy 2 người (`evidence/extra_xe_may/review.csv`) |
| Bùi Công Đạt (TV5) · 2A202603068 | Đọc tài liệu, phân xử bất đồng, phân tích lỗi, ghép báo cáo |

**Bước demo:** Sửa `QUERIES` sang "ô trên bãi biển nắng" rồi chạy lại Ô 5 để thấy top-5 đổi sang ảnh nắng. Như vậy CLIP thực sự dùng điều kiện thời tiết trong câu mô tả.

**Thử thách bổ sung (+15), `evidence/bonus.csv`:**

| Cách | Đúng / 20 |
| --- | --- |
| CLIP 4 câu (đề xuất) | 10 (50%) |
| CLIP 1 câu (ablation) | 9 (45%) |
| Nhãn person+umbrella rồi CLIP (kết hợp) | 11 (55%) |

Nhận xét:
- Dùng 4 câu thay vì 1 câu chỉ thêm 1 ảnh đúng, và lọc nhãn trước khi xếp bằng CLIP cũng chỉ thêm 1 ảnh. Cả hai chênh lệch đều trong phạm vi 1 ảnh (5 điểm phần trăm), nên chưa đủ để kết luận là có ích.
- Lọc nhãn `person`+`umbrella` không giúp nhiều vì lỗi của CLIP không nằm ở việc thiếu ô hay thiếu người, mà ở điều kiện mưa. Nhãn lớp không chứa thông tin này.

**Giải thích một ca sai khi demo:** `coco-540466`, hạng 3 của CLIP ([ảnh](http://images.cocodataset.org/val2017/000000540466.jpg)). Cả hai người kiểm đều ghi "trời không mưa"/"trời khô": ảnh có người cầm ô, nhưng không thấy hạt mưa, đường ướt hay vũng nước, nên điều kiện (2) không thỏa và ảnh bị chấm Sai. CLIP chấm điểm cao vì ảnh khớp mạnh với phần "person holding an umbrella" trong câu mô tả.
