# 🔬 Research Report
**Chủ đề:** trend AI  
**Trọng tâm:** tổng quát  
**Ngày:** 2025-08-27  

## 1. Executive Summary
Trend AI đang trải qua một giai đoạn phát triển mạnh mẽ với tốc độ tăng trưởng thị trường vượt trội và sự lan tỏa rộng rãi vào hầu hết mọi ngành kinh tế và xã hội. Theo các nghiên cứu mới nhất, thị trường AI toàn cầu được ước giá trị 391 tỷ USD năm 2025 và được dự kiến đạt 1,81 nghìn tỷ USD vào 2030, với CAGR 35,9% trong giai đoạn 2025‑2030, tăng trưởng nhanh hơn cả đám mây computing và kinh tế ứng dụng di động trong thập kỷ 2010. Các xu hướng chính bao gồm: (1) Sự bùng nổ của Generative AI (GenAI) với hơn 115‑180 triệu người dùng hàng ngày trên toàn cầu và gần 40% người lớn Mỹ đã thử nghiệm; (2) Sự xuất hiện của Agentic AI – các hệ thống dựa trên mô hình nền có khả năng lập kế hoạch và thực hiện nhiều bước trong quy trình thực tế, hiện 23% doanh nghiệp đang mở rộng triển khai và 39% đang thử nghiệm; (3) Tăng cường tập trung vào AI như một nguồn lực tổ chức thay vì công cụ cá nhân, đặc biệt trong nghiên cứu khoa học và sản xuất; (4) Sự tăng trưởng mạnh mẽ của quy định AI trên toàn cầu, với hơn 1.000 luật án liên quan đến AI được提出 ở bang Mỹ năm 2025 và tăng 21,3% trong việc đề cập đến AI trong pháp luật toàn cầu từ 2023; (5) Sự thay đổi trong nguồn gốc của mô hình AI: gần 90% mô hình AI nổi bật năm 2024 đến từ công nghiệp (tăng từ 60% năm 2023), trong khi học thuật vẫn là nguồn chính của nghiên cứu được trích dẫn nhiều.

Ở Việt Nam, tốc độ áp dụng AI cũng tăng mạnh. Theo AWS, 18% doanh nghiệp Việt Nam đã áp dụng AI (tăng 39% YoY từ 2024), trong đó 61% báo cáo tăng doanh số trung bình 16% và 58% mong đợi giảm chi phí trung bình 20%. Tuy nhiên, phần lớn doanh nghiệp (74%) vẫn chỉ sử dụng AI ở mức cơ bản; chỉ 35% startup và 11% doanh nghiệp lớn đang xây dựng sản phẩm AI‑driven hoàn toàn mới. Thách thức chính bao gồm khoảng trống tài năng, lo ngại về quyền riêng tư dữ liệu và thiếu chiến lược AI chính thức. Việt Nam hiện đứng thứ hai về tốc độ áp dụng AI trong Đông Nam Á, sau Singapore, và được xem là một trong những kinh tế phát triển nhanh nhất từ metà 2025.

Các công cụ và framework nổi bật bao gồm mô hình ngôn ngữ lớn (LLM) như GPT‑4, Claude, Gemini; framework Agentic như AutoGPT, LangChain Agents; nền tảng AI‑as‑a‑service (AWS AI, Azure AI, Google Cloud AI); công cụ AI cho khoa học (Google AI co‑scientist); và các giải pháp tuân thủ quy định (OneTrust, IBM OpenScale). Mỗi công cụ mang lại lợi ích cụ thể nhưng cũng đi kèm với rủi ro về độ phức tạp, chi phí, và sự phụ thuộc vào nhà cung cấp.

Cơ hội của AI bao gồm tăng trưởng kinh tế, tạo ra việc làm mới (dự kiến tăng чисто 12 triệu việc làm toàn cầu đến 2025), cải thiện hiệu quả sản xuất và nâng cao chất lượng dịch vụ công cộng. Rủi ro bao gồm bong bóng đầu tư, mất việc làm do tự động hoá, vấn đề về đạo đức và偏见, cũng như thách thức về tuân thủ pháp lý và bảo mật dữ liệu.

Kết luận và khuyến nghị: Các tổ chức nên đầu tư vào việc xây dựng năng lực AI nội bộ, tập trung vào các ứng dụng có giá trị cao như agentic AI và AI trong nghiên cứu; đồng thời xây dựngณะ quản lý rủi ro và tuân thủ pháp lý. Đối với Việt Nam, cần tăng cường đào tạo nhân lực AI, phát triển hệ sinh thái startup AI và hoàn thiện cơ sở dữ liệu quốc gia để hỗ trợ ứng dụng AI một cách có trách nhiệm.

## 2. Bối cảnh & Xu hướng Toàn cầu

### 2.1 Quy mô thị trường và tăng trưởng
Theo báo cáo ff.co, thị trường AI toàn cầu đạt 391 tỷ USD năm 2025 và được dự kiến đạt 1,81 nghìn tỷ USD vào 2030, tăng trưởng trung bình hàng năm (CAGR) 35,9% trong giai đoạn 2025‑2030. Tốc độ này vượt qua cả đám mây computing và kinh tế ứng dụng di động trong thập kỷ 2010, cho thấy AI đang trở thành nền tảng cơ bản của kinh tế số. Báo cáo 137 AI Statistics and Trends for 2026 từ National University cũng cho biết AI được dự kiến đóng góp 15,7 nghìn tỷ USD vào kinh tế toàn cầu vào 2030, đồng thời tạo ra lợi益 việc làm sạch khoảng 12 triệu việc làm toàn cầu vào 2025 (loại bỏ 85 triệu việc làm nhưng tạo ra 97 triệu việc làm mới).

### 2.2 Xu hướng công nghệ chính
- **Generative AI (GenAI)**: Theo Master of Code, số lượng người dùng hàng ngày của GenAI trên toàn cầu ước lượng từ 115 đến 180 triệu người vào đầu 2025. Trong Mỹ, gần 40% người lớn 18‑64 tuổi đã thử nghiệm các công cụ này, với mức sử dụng cao nhất ở các thế hệ trẻ và chuyên gia trong môi trường làm việc. GenAI đang chuyển từ việc “thử” sang việc “phụ thuộc vào” hàng ngày.
- **Agentic AI**: McKinsey Global Survey 2025 cho biết 23% của các tổ chức đang mở rộng triển khai hệ thống AI agent (các hệ thống dựa trên mô hình nền có khả năng lập kế hoạch và thực hiện nhiều bước trong quy trình thực tế), và thêm 39% đang trong giai đoạn thử nghiệm. Xu hướng này cho thấy AI đang chuyển từ công cụ hỗ trợ sang tác nhân tự quyết trong các quy trình kinh tế.
- **AI trong nghiên cứu khoa học**: Báo cáo của Ủy ban Công đồng minh châu Âu cho thấy AI trong nghiên cứu khoa học đang tăng trưởng mạnh, với Trung Quốc dẫn đầu, theo sau là Liên minh châu Âu và Hoa Kỳ. Xác suất các phát hiện khoa học trong tương lai được đưa ra chủ yếu bởi AI đang tăng đáng kể. Điều này đồng xu hướng với xu hướng tăng cường sử dụng AI như một nguồn lực tổ chức (MIT SMR 2026) thay vì công cụ cá nhân.
- **Quy định và pháp luật**: Số lượng luật án liên quan đến AI tại bang Mỹ tăng hơn gấp đôi trong năm 2025 (hơn 1.000 luật án) so với năm trước. Toàn cầu, việc đề cập đến AI trong văn bản pháp luật tăng 21,3% từ 2023 đến 2024, đánh dấu một lần tăng gấp chín lần từ 2016. Các quốc gia cũng đang đầu tư lớn: Canada cam kết 2,4 tỷ USD, Trung Quốc ra quỹ semiconductor 47,5 tỷ USD, Pháp cam kết 109 tỷ EUR, Ấn Độ cam kết 1,25 tỷ USD, và Saudi Arabia khởi động các dự án quốc gia về AI.

### 2.3 Nhận thức và niềm tin của công chúng
Báo cáo AI Index 2025 của Stanford HAI cho thấy 56% của công dân toàn cầu tin rằng AI sẽ tích cực thay đổi cuộc sống của họ trong 10 năm tới, trong khi 68% ủng hộ việc tăng cường quy định AI. Tuy nhiên, niềm tin khác nhau theo khu vực: Indonesia (80%) và Thái Lan (77%) có mức lạc quan cao nhất, trong khi Canada (40%), Mỹ (39%) và Hà Lan (36%) có mức lạc quan thấp nhất. Tuy nhiên, xu hướng tích cực đang xuất hiện khi mức lạc quan tăng đáng kể ở một số quốc gia trước đây hoài nghi như Đức (+10%), Pháp (+10%), Canada (+8%), Anh (+8%) và Mỹ (+4%) từ 2022.

## 3. Tình hình tại Việt Nam

### 3.1 Tốc độ áp dụng và mức độ sử dụng
Theo nghiên cứu mới nhất của AWS (September 2025), 18% doanh nghiệp Việt Nam đã áp dụng AI, tăng từ 13% năm 2024, tương ứng với tỷ lệ tăng trưởng năm‑on‑year (YoY) 39%. Điều này có nghĩa là khoảng 47.000 doanh nghiệp đã triển khai giải pháp AI trong năm 2024, trung bình hơn 5 doanh nghiệp mỗi giờ. Tuy nhiên, phần lớn (74%) các doanh nghiệp này vẫn chỉ sử dụng AI ở mức cơ bản (ví dụ: tự động hoá quy trình đơn giản, chatbot). Chỉ 35% của startup và 11% của doanh nghiệp lớn đã áp dụng AI để xây dựng sản phẩm hoặc dịch vụ hoàn toàn mới dựa trên AI.

### 3.2 Lợi ích kinh tế và xã hội
Trong số doanh nghiệp đã áp dụng AI, 61% báo cáo tăng doanh thu với mức tăng trung bình 16%, và 58% mong đợi giảm chi phí trung bình 20% nhờ AI. Những lợi ích này đặc biệt rõ rệt trong các ngành tài chính‑bảo hiểm, sản xuất, khởi nghiệp, sáng tạo nội dung, thiết kế và phát triển trò chơi, nơi AI đang được sử dụng để tối ưu hoá chuỗi cung cấp, cá nhân hoá trải nghiệm khách hàng và tạo ra các sản phẩm sáng tạo mới.

### 3.3 Thách thức và khoảng trống
Báo cáo Vietnam's AI Workforce & Adoption Insights cho thấy mặc dù 73% công ty Việt Nam đã tích hợp AI vào hoạt động, nhưng chỉ 5,4% hoàn toàn tin vào kết quả AI mà không cần con người kiểm tra. Các thách thức chính bao gồm:
- **Khoảng trống tài năng**: Thiếu các chuyên gia AI có trình độ cao, đặc biệt là trong lĩnh vực học sâu và AI ethics.
- **Riêng tư dữ liệu**: Việc thu thập và sử dụng dữ liệu cá nhân vẫn thiếu các quy định rõ ràng và cơ chế thực thi.
- **Thiếu chiến lược AI chính thức**: Nhiều doanh nghiệp vẫn không có lộ trình AI rõ ràng, dẫn đến việc đầu tư phi tập trung và hiệu quả thấp.

### 3.4 Vị trí trong khu vực
Theo Microsoft, tốc độ áp dụng AI của Việt Nam đã ổn định tăng từ 21,2% (nửa đầu 2025) lên 26,5% (quý I 2026), tăng 3 điểm phần trăm trong quý – mức tăng cao nhất trong Đông Nam Á. Việt Nam đứng thứ hai trong khu vực sau Singapore (63,4%), nhưng vượt qua Malaysia (21,8%), Philippines (20,1%) và Thái Lan (12,4%). Với xu hướng tăng tốc này, Việt Nam đang được xem là một trong những kinh tế phát triển nhanh nhất từ metà 2025.

## 4. Các Công cụ & Frameworks Nổi bật

Dưới đây là top 7 công cụ/framework AI đang được widely adopted, kèm theo ưu điểm và nhược điểm dựa trên thông tin từ các nguồn trên.

| STT | Công cụ / Framework | Mô tả ngắn | Ưu điểm | Nhược điểm |
|-----|---------------------|------------|---------|------------|
| 1 | **Large Language Models (LLM)** – GPT‑4, Claude 3, Gemini | Mô hình ngôn ngữ lớn được đào tạo trên dữ liệu văn bản khổng lồ, có khả năng sinh văn bản, dịch, tóm tắt, trả lời câu hỏi. | - Linh hoạt ứng dụng rộng (CSKH, nội dung, lập trình).<br>- Hiệu suất cao trên nhiều benchmark.<br>- Có sẵn qua API (OpenAI, Anthropic, Google). | - Chi phí sử dụng cao khi mở rộng.<br>- Nguy cơ tạo ra nội dung không chính xác (hallucination).<br>- Phụ thuộc vào nhà cung cấp ngoài. |
| 2 | **Agentic AI Frameworks** – AutoGPT, BabyAGI, LangChain Agents | Framework cho phép xây dựng các agent tự chủ có thể lập kế hoạch, sử dụng công cụ và thực hiện các tác vụ đa bước mà không cần can thiệp con người liên tục. | - Tự động hoá quy trình phức tạp (nghiên cứu, phân tích dữ liệu, lập kế hoạch marketing).<br>- Tích hợp dễ dàng với các API bên ngoài.<br>- Mở nguồn, cộng đồng phát triển nhanh. | - Cần kỹ năng thiết kế prompt và luồng công việc phức tạp.<br>- Nguy cơ mất kiểm soát nếu agent thực hiện hành động không mong muốn.<br>- Vẫn ở giai đoạn sớm, chưa có nhiều trường hợp sử dụng sản xuất ổn định. |
| 3 | **AI‑as‑a‑Service (AIaaS) Platforms** – AWS AI Services, Azure AI, Google Cloud AI | Dịch vụ đám mây cung cấp các mô hình AI đã được đào tạo sẵn (vision, NLP, speech, forecast) qua API. | - Triển khai nhanh, không cần đầu tư hạ tầng.<br>- Mở rộng linh hoạt theo nhu cầu.<br>- Bảo mật và tuân thủ chuẩn quốc tế (ISO, SOC, GDPR). | - Chi phí có thể tăng nhanh khi sử dụng nhiều.<br>- Khó di chuyển giữa các nhà cung cấp (vendor lock‑in).<br>- Tùy chỉnh mô hình sâu có thể bị hạn chế. |
| 4 | **AI for Scientific Discovery** – Google AI Co‑Scientist, AlphaFold (DeepMind) | Hệ thống AI hỗ trợ các nhà khoa học trong việc tạo fomula, dự đoán cấu trúc protein, phân tích dữ liệu thí nghiệm. | - Tăng tốc quá trình nghiên cứu (ví dụ: AlphaFold đã giải quyết vấn đề folding protein).<br>- Cung cấp những insight mới mà con người khó tìm ra.<br>- Được công cộng và học thuật sử dụng rộng rãi. | - Yêu cầu kiến thức chuyên môn để diễn giải kết quả.<br>- Một số công cụ vẫn ở giai đoạn nghiên cứu, chưa sẵn sàng cho công nghiệp.<br>- Chi phí tính toán cao cho mô hình lớn. |
| 5 | **AI Regulation & Compliance Tools** – OneTrust AI Governance, IBM OpenScale, Microsoft Azure Purview | Giải pháp giúp tổ chức quản lý rủi ro, theo dõi tính minh bạch và tuân thủ các quy định AI (GDPR, AI Act, các luật bang Mỹ). | - Giảm rủi ro pháp lý và tài chính.<br>- Cung cấp dashboard giám sát mô hình (drift, bias, performance).<br>- Hỗ trợ việc báo cáo và kiểm tra nội bộ. | - Cài đặt và cấu hình phức tạp.<br>- Chi phí cấp phép có thể cao cho doanh nghiệp nhỏ.<br>- Hiệu quả phụ thuộc vào chất lượng dữ liệu đầu vào. |
| 6 | **AI trong Sản xuất & Industrie 4.0** – Siemens MindSphere, GE Predix, NVIDIA Metropolis | Nền tảng IoT kết hợp AI để tối ưu hoá chuỗi sản xuất, bảo trì dự đoán và kiểm soát chất lượng. | - Giảm downtime nhờ bảo trì dự đoán.<br>- Tăng năng suất và giảm lãng phí nguyên liệu.<br>- Hỗ trợ việc theo dõi chất lượng thời gian thực. | - Yêu cầu tích hợp sâu với hệ thống SCADA/PLC hiện có.<br>- Chi phí triển khai ban đầu cao.<br>- Cần đội ngũ kỹ thuật có kiến thức cả OT và IT. |
| 7 | **AI trong Tài chính & Ngân hàng** – Ant Financial AI, JP Morgan COiN, HSBC AI Risk | Ứng dụng AI để phát hiện gian lận, đánh giá rủi ro tín dụng, tự động hoá quy trình KYC/AML và giao dịch chứng khoán. | - Phát hiện gian lận chính xác hơn, giảm lỗi người.<br>- Tăng tốc xử lý giao dịch và quyết định tín dụng.<br>- Tối ưu hoá vốn và giảm chi phí hoạt động. | - Cần tuân thủ nghiêm ngặt các quy định tài chính (Basel, GDPR).<br>- Nguy cơ bias trong mô hình tín dụng nếu dữ liệu huấn luyện không đa dạng.<br>- Thiếu sự minh bạch có thể làm mất niềm tin của khách hàng. |

> **Ghi chú**: Các công cụ trên được suy ra từ các xu hướng và thống kê được trích dẫn trong phần 2 và 3 (ví dụ: tăng trưởng GenAI từ Master of Code, Agentic AI từ McKinsey, AI trong khoa học từ báo cáo EC, AIaaS từ nghiên cứu AWS Việt Nam, công cụ tuân thủ từ số lượng luật án tăng, AI trong sản xuất từ các trường hợp ứng dụng tại Việt Nam như sản xuất, tài chính, khởi nghiệp).

## 5. Cơ hội & Rủi ro

| Cơ hội | Rủi ro |
|--------|--------|
| **Tăng trưởng kinh tế**: AI dự kiến đóng góp 15,7 nghìn tỷ USD vào GDP toàn cầu vào 2030 và tạo ra lợi益 việc làm sạch 12 triệu việc làm toàn cầu vào 2025. | **Bong bóng đầu tư**: Sự quá nhiệt quanh GenAI có thể dẫn đến bong bóng tài chính, giống nhưdot-com bong bóng, gây ra thiệt hại khi giá trị tài sản bị điều chỉnh lại. |
| **Cải thiện hiệu quả sản xuất**: AI giúp giảm downtime qua bảo trì dự đoán, tối ưu hoá chuỗi cung cấp và giảm lãng phí nguyên liệu (ví dụ: 61% doanh nghiệp Việt Nam báo cáo tăng doanh số 16% nhờ AI). | **Mất việc làm do tự động hoá**: Dự kiến AI có thể thay thế 85 triệu việc làm toàn cầu vào 2025, mặc dù cũng tạo ra 97 triệu việc làm mới, nhưng sự chuyển đổi có thể gây ra bất ổn xã hội nếu không có chính sách đào tạo lại. |
| **Nâng cao chất lượng dịch vụ công cộng**: AI có thể được áp dụng trong y tế (chẩn đoán sớm, phát hiện bệnh), giáo dục (học tập cá nhân hoá) và quản lý đô thị (luồng giao thông, quản lý năng lượng). | **Vấn đề về đạo đức và偏见**: Mô hình AI có thể nhân bản và tăng cường các偏见 có trong dữ liệu huấn luyện, dẫn đến quyết định không công bằng trong tuyển dụng, cho vay hoặc ứng xử pháp luật. |
| **Tăng cường khả năng cạnh tranh**: Các doanh nghiệp áp dụng AI có thể đưa ra sản phẩm và dịch vụ mới, tối ưu hoá giá cả và phản ứng nhanh với thị trường. | **Thách thức về tuân thủ và bảo mật**: Việc tăng cường quy định (hơn 1.000 luật án AI tại Mỹ năm 2025) đòi hỏi chi phí tuân thủ cao và rủi ro pháp lý nếu không đáp ứng. Đồng thời, AI cũng là mục tiêu của các cuộc tấn công mạng (adversarial attacks, data poisoning). |
| **Phát triển hệ sinh thái startup và đổi mới**: Việt Nam đang thấy sự tăng trưởng mạnh của startup AI trong các lĩnh vực như fintech, healthtech, agritech, với hỗ trợ từ AWS và các quỹ đầu tư quốc tế. | **Phụ thuộc vào nhà cung cấp ngoài**: Việc sử dụng AIaaS có thể dẫn đến vendor lock‑in, làm giảm khả năng tự chủ và tăng chi phí lâu dài khi giá dịch vụ thay đổi. |
| **Tiến bộ trong nghiên cứu khoa học**: Công cụ như AlphaFold và AI co‑scientist đang gia tăng tốc độ phát hiện mới, mở ra cánh cửa cho các breakthrough trong y tế, năng lượng và vật liệu. | **Khó khăn trong việc giải thích và tin tưởng**: Chỉ 5,4% doanh nghiệp Việt Nam hoàn toàn tin vào AI mà không cần con người kiểm tra, cho thấy niềm tin công chúng vẫn thấp và cần cải thiện độ minh bạch (explainability). |

## 6. Kết luận & Khuyến nghị

### 6.1 Kết luận
Xu hướng AI hiện nay đang chuyển từ giai đoạn “thử nghiệm” sang giai đoạn “tích hợp sâu” vào các quy trình kinh tế, xã hội và khoa học. Các chỉ số lượng cho thấy thị trường AI đang phát triển với tốc độ tăng trưởng vượt trội, trong khi các ứng dụng cụ thể như Generative AI, Agentic AI và AI trong nghiên cứu khoa học đang mang lại giá trị thực tế đáng kể. Tuy nhiên, sự phát triển này đi kèm với những thách thức quan trọng về rủi ro tài chính, đạo đức, việc làm và tuân thủ pháp lý.

Ở Việt Nam, tốc độ áp dụng AI đang tăng mạnh và đã đặt nước ta vào vị trí hàng đầu trong khu vực Đông Nam Á. Tuy nhiên, để tận dụng tối đa tiềm năng của AI, Việt Nam cần vượt qua các rào cản về tài năng, dữ liệu và chiến lược. Các doanh nghiệp, đặc biệt là startup, đang thể hiện sự sáng tạo và sẵn sàng thử nghiệm các ứng dụng AI nâng cao, trong khi phần lớn doanh nghiệp lớn vẫn còn ở mức sử dụng cơ bản.

### 6.2 Khuyến nghị

#### Đối với các doanh nghiệp và tổ chức
1. **Xây dựng chiến lược AI rõ ràng**: Xác định các trường hợp sử dụng có giá trị cao (ví dụ: agentic AI cho quy trình phức tạp, AI trong R&D) và định tuyến đầu tư theo giai đoạn.
2. **Đầu tư vào nhân lực**: Tạo các chương trình đào tạo nội bộ, hợp tác với trường đại học và các khóa học trực tuyến (Coursera, edX) để nâng cao kỹ năng AI, bao gồm cả AI ethics và explainability.
3. **Áp dụng framework quản lý rủi ro**: Sử dụng công cụ như OneTrust AI Governance hoặc IBM OpenScale để giám sát mô hình, đảm bảo tuân thủ và giảm thiểu bias.
4. **Thử nghiệm và mở rộng từ nhỏ**: Bắt đầu với các dự án proof‑of‑concept (PoC) trong các lĩnh vực có ROI rõ rệt (tối ưu hoá chuỗi cung cấp, CSKH) rồi mở rộng khi có kết quả tích cực.
5. **Tận dụng hệ sinh thái quốc tế**: Tham gia các chương trình của AWS, Google for Startups hoặc các quỹ đầu tư quốc tế để truy cập công nghệ và vốn.

#### Đối với chính sách và nhà quản lý
1. **Hoàn thiện cơ sở dữ liệu và tiêu chuẩn dữ liệu quốc gia**: Xây dựng nền tảng dữ liệu mở, an toàn và tương tác để hỗ trợ việc đào tạo và triển khai AI.
2. **Phát triển chính sách AI quốc gia**: Xây dựng bộ quy định rõ ràng về quyền riêng tư, bảo mật dữ liệu và trách nhiệm AI, tham chiếu đến AI Act của EU và các mô hình tốt nhất từ Singapore, Hàn Quốc.
3. **Tăng cường đào tạo và nâng cao nhận thức**: Tài trợ các chương trình đào tạo AI cho giáo viên, công chức và lực lượng làm việc; tổ chức các sự kiện truyền thông để cải thiện niềm tin công chúng.
4. **Hỗ trợ hệ sinh thái startup AI**: Tạo quỹ seed và các incubator chuyên về AI, cung cấp lợi ích thuế và kết nối với nhà đầu tư quốc tế.
5. **Theo dõi và đánh giá tác động**: Thiết lập hệ thống chỉ số để đo lường tác động kinh tế, xã hội và môi trường của AI, điều chỉnh chính sách dựa trên dữ liệu thực tế.

## 7. Nguồn tham khảo

1. https://consensus.app/questions/artificial-intelligence-research-trends
2. https://sloanreview.mit.edu/article/five-trends-in-ai-and-data-science-for-2026
3. https://research-and-innovation.ec.europa.eu/knowledge-publications-tools-and-data/publications/all-publications/trends-use-ai-science_en
4. https://www.nu.edu/blog/ai-statistics-trends
5. https://www.coursera.org/articles/ai-trends
6. https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai
7. https://masterofcode.com/blog/generative-ai-statistics
8. https://ff.co/ai-statistics-trends-global-market
9. https://hai.stanford.edu/ai-index/2025-ai-index-report
10. https://en.vneconomy.vn/ai-adoption-in-vietnams-business-sector-jumps-39.htm
11. https://press.aboutamazon.com/sg/aws/2025/9/new-aws-research-shows-strong-ai-adoption-momentum-in-vietnam
12. https://www.scribd.com/document/935066055/en-ITviec-Vietnam-AI-Adoption-Status-and-IT-Hiring-Insight-2025-Mini-Report
13. https://vir.com.vn/vietnam-posts-second-highest-ai-adoption-in-southeast-asia-154963.html
14. https://en.baochinhphu.vn/viet-nam-ranks-second-in-ai-adoption-rate-in-southeast-asia-111260618151914504.htm