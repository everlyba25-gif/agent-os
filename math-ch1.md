### CHƯƠNG 1: SỐ (NUMBERS)

Đây là một cuốn sách nói về sự biến đổi của các hình thái: từ hình ảnh thành chữ số, từ chữ số thành nhận định, và từ nhận định thành từ ngữ. Các máy tính có thể thực hiện những phép tính như vậy với tốc độ không thể đếm nổi, nhưng phần toán học thổi sức sống vào tất cả những điều đó phần lớn lại là tri thức cổ xưa. Các mô hình đại số và hình học đã hiện diện từ rất lâu trước khi những chiếc máy tính đầu tiên được chế tạo. Hai câu hỏi đứng ở điểm khởi đầu của con đường này:

  * **Toán học là gì?**
  * **Trí tuệ máy (machine intelligence) là gì?**

Đối với câu hỏi thứ nhất, có một câu trả lời thực tế: *Toán học là khoa học về các mô hình (patterns)*. Số học nghiên cứu các mô hình của số; hình học nghiên cứu các mô hình của hình dáng; đại số nghiên cứu các mô hình của phép toán; giải tích nghiên cứu các mô hình của sự thay đổi; động lực học nghiên cứu các mô hình của hành vi; và xác suất nghiên cứu các mô hình của sự ngẫu nhiên. Các nhánh của chủ đề này ít mang tính tình cờ của lịch sử mà giống như các mặt của một viên kim cương, mỗi mặt phản chiếu tất cả các mặt khác một cách nội tại và vĩnh cửu. Một số mô hình nằm ngay trước mắt, trong khi một số khác – như số nguyên tố – lại tinh tế và chỉ hiển hiện với những ai đã học cách quan sát có kỷ luật.

Câu hỏi thứ hai mờ nhạt hơn, vì trí tuệ đã thách thức mọi định nghĩa trong suốt thời gian từ ngữ này được sử dụng. Tuy nhiên, khi hỏi về một chiếc máy, nó thu hẹp lại thành một điều có thể thử nghiệm: *Một chiếc máy đang làm gì khi nó thể hiện hành vi thông minh?* Một câu trả lời thực tế là: khi một chiếc máy truyền tải một mô hình sang các trường hợp mà nó chưa từng gặp phải, nó làm điều đó bằng cách **học**. Trí tuệ máy trích xuất các mô hình từ dữ liệu thực tế, thay vì đọc ra các quy tắc sẵn có.

Hãy xét một chữ số viết tay: không có quy tắc chắc chắn nào phân biệt được một số 4 viết ngoằn ngoèo với một số 9, vì vòng lặp có thể khép lại, nét đứng có thể nghiêng, và nét chữ của mỗi người lại một khác. Được quét ở độ phân giải khiêm tốn, mỗi chữ số chuyển thành một lưới gồm 28 × 28 mức độ xám, tức là một danh sách gồm 784 chữ số. Một chồng gồm 60.000 danh sách như vậy, nếu quan sát bằng mắt thường, chỉ là sự hỗn loạn. Thế nhưng, một chiếc máy được cho xem những danh sách đó — mỗi danh sách đi kèm nhãn ghi chữ số mà nó mô tả — có thể học cách đọc gần như không mắc lỗi. Trí tuệ đã tiến hóa, như một sản phẩm của sự học.

-----

**Câu hỏi: Tại sao điều này lại hoạt động?**

Gộp lại với nhau, hai câu trả lời mô tả một hoạt động duy nhất từ hai cực đối lập. Toán học cung cấp các cấu trúc: số, không gian, sự thay đổi và sự ngẫu nhiên; trong khi một cỗ máy học cảm nhận được những cấu trúc đó đang hoạt động trong dữ liệu nguyên bản. Một nhà toán học gọi tên một mô hình và chứng minh rằng nó bắt buộc phải đúng; một cỗ máy học xấp xỉ một mô hình và được đánh giá qua từng câu trả lời, không có sự chứng minh nào đảm bảo câu trả lời tiếp theo sẽ đúng. Toán học cung cấp các mô hình, và sự học tiến hóa để khắc họa chúng. Cuốn sách này đứng ở nơi hai đường hướng đó gặp nhau, và đưa ra cho cỗ máy một câu hỏi của nhà toán học.

Trả lời câu hỏi này đòi hỏi toàn bộ cuốn sách, vốn kết thúc ở các cỗ máy hiện đang viết tin nhắn, bài thơ và sách. Mỗi cỗ máy trong cuốn sách này học bằng cách điều chỉnh các chữ số, và vì vậy, nơi bắt đầu chính là bản thân các chữ số — những đối tượng kỳ lạ hơn rất nhiều so với những gì trường tiểu học gợi mở.

-----

### NHỮNG HÒN ĐÁ NGÁNG ĐƯỜNG (STUMBLING BLOCKS)

Mỗi chữ số trên bàn phím máy tính bỏ túi từng là một điều mới lạ, và không ít lần bị chính những người sử dụng nó gọi là vô lý.

**Số Không (Zero)** bắt đầu như một dấu vết cho một khoảng trống — cách để phân biệt 25 với 205 — và chỉ sau đó mới trở thành một số theo đúng nghĩa. Vào năm 628, nhà thiên văn học Brahmagupta đã định nghĩa số không là những gì còn lại khi một số bị trừ đi chính nó, và ông đã viết ra các quy tắc tính toán với nó, cùng với các quy tắc cho hai loại đại lượng mà ông gọi là *tài sản* (fortunes) và *nợ nần* (debts):

> *Một khoản nợ trừ đi số không là một khoản nợ.*  
> *Một tài sản trừ đi số không là một tài sản.*  
> *Số không trừ đi số không là số không.*  
> *Tích hoặc thương của hai khoản nợ là một tài sản.*

*Tài sản* và *nợ nần* của ông chính là số dương và số âm, và quy tắc cuối cùng của ông là quy tắc mà mọi học sinh đều gặp: *âm nhân âm thành dương*, được phát biểu từ nhiều thế kỷ trước. Ông chỉ làm sai một quy tắc khi tuyên bố rằng số không chia cho số không bằng số không, trong khi thực tế mọi số đều có thể đóng vai trò là thương số đó, dẫn đến việc không có số nào được chọn và phép chia bị bỏ ngỏ (không xác định).

Châu Âu chấp nhận các số nợ chậm hơn. Cardano, vào năm 1545, gọi các nghiệm âm của phương trình là *nghiệm giả* (fictitious), và Descartes, vào năm 1637, vẫn gọi chúng là *nghiệm sai* (false).

-----

**Đường chéo của hình vuông** thậm chí còn tồi tệ hơn. Người theo trường phái Pythagoras ở thế kỷ 6 và 5 TCN giữ quan điểm rằng các số nguyên và tỷ lệ của chúng giải thích được mọi thứ, nhưng đường chéo của một hình vuông cạnh 1 từ chối điều đó. Theo định lý mang tên họ, độ dài $d$ của nó thỏa mãn:

$$d^2 = 1^2 + 1^2 = 2 \\implies d = \\sqrt{2}$$

Và $\\sqrt{2}$ không phải là tỷ lệ của các số nguyên. Giả sử nó là một tỷ lệ, với $\\sqrt{2} = \\frac{p}{q}$ và phân số ở dạng tối giản (tức $p$ và $q$ không cùng là số chẵn). Bình phương hai vế cho $p^2 = 2q^2$, nên $p^2$ là số chẵn. Bình phương của một số lẻ là số lẻ, do đó bản thân $p$ phải là số chẵn, tức $p = 2r$. Khi đó $4r^2 = 2q^2$, suy ra $q^2 = 2r^2$ là số chẵn, và $q$ cũng là số chẵn. Cả hai đều chẵn — điều mà giả thiết phân số tối giản đã cấm — vậy không có phân số nào như thế tồn tại.

Một số không phải là tỷ lệ được gọi là **số vô tỷ** (irrational), nghĩa là không có gì tồi tệ hơn việc nó không phải phân số. Các tác giả cổ đại kể về một người theo trường phái Pythagoras đã bị chết đuối trên biển vì tiết lộ những số như vậy cho người ngoài. Câu chuyện có lẽ không đúng; nhưng các số đó thì có thật.

-----

**Căn bậc hai của một số âm** có lẽ là điều bị phản đối mạnh mẽ nhất. Bình phương của mọi số thực đều là số dương hoặc số không, do đó $x^2 + 1 = 0$ không có nghiệm thực, và trong phần lớn lịch sử, phản ứng đúng đắn đối với một phương trình như vậy là bỏ cuộc.

Thế kỷ 16 chứng kiến một cách tiếp cận khác. Áp dụng cho $x^3 = 15x + 4$, công thức cho phương trình bậc ba mà Cardano xuất bản năm 1545 cho ra:

$$x = \\sqrt\[3\]{2 + \\sqrt{-121}} + \\sqrt\[3\]{2 - \\sqrt{-121}}$$

Mặc dù phương trình có nghiệm thực rõ ràng là $x = 4$. Năm 1572, Rafael Bombelli đã chỉ ra hai câu trả lời này thống nhất như thế nào. Coi $\\sqrt{-1}$ là một số tuân theo các quy tắc thông thường, với $(\\sqrt{-1})^2 = -1$, và khai triển:

$$(2 + \\sqrt{-1})^3 = 8 + 12\\sqrt{-1} - 6 - \\sqrt{-1} = 2 + 11\\sqrt{-1} = 2 + \\sqrt{-121}$$

Căn bậc ba thứ nhất do đó là $2 + \\sqrt{-1}$, căn thứ hai là $2 - \\sqrt{-1}$, và tổng của chúng bằng 4. Con đường dẫn đến một câu trả lời thực đã đi qua các căn bậc hai của số âm và bước ra ở phía bên kia. Bombelli thú nhận rằng ý tưởng này ban đầu đối với ông có vẻ "dựa vào sự ngụy biện hơn là sự thật". Descartes đã gọi các đại lượng như vậy là **số ảo** (imaginary), và cái tên đó không phải là một lời khen ngợi.

Cách giải quyết hiện đại là một quy định sắc lệnh. Cho $i$ là một số có bình phương bằng $-1$:

$$i^2 = -1$$

và để nó tuân theo mọi quy tắc số học mà nó có thể. Khi đó:

$$x^2 + 1 = (x + i)(x - i)$$

và phương trình vốn không có nghiệm nay có hai nghiệm: $i$ và $-i$. Không có gì trong số học bị phá vỡ. Cái tên *ảo* vẫn tồn tại, mặc dù $i$ không có gì hư cấu hơn $-1$.

-----

### CÁC NẤC THANG (RUNGS)

Những hòn đá ngáng đường xếp thành một hàng. Bắt đầu với **số tự nhiên**:

$$\\mathbb{N} = {0, 1, 2, 3, ...}$$

các số đếm cùng với số không, nơi bất kỳ hai số nào cũng có thể cộng hoặc nhân và kết quả lại là một số tự nhiên. Phép trừ lại là chuyện khác, vì $3 - 5$ không có câu trả lời trong tập số tự nhiên. Bắt buộc phải có phép trừ, và các câu trả lời buộc số âm phải xuất hiện, tạo thành tập **số nguyên** $\\mathbb{Z}$. Phép chia trong $\\mathbb{Z}$ bị rạn nứt, vì $2 \\div 3$ không có đáp án trong $\\mathbb{Z}$. Bắt buộc phải có phép chia tạo ra phân số: tập **số hữu tỷ** $\\mathbb{Q}$. Trong các phân số, phép rút căn bậc hai thất bại, và bắt buộc phải có nó tạo ra số vô tỷ.

Căn bậc hai vẫn chưa hoàn thiện đường số. Số $\\pi$, tỷ lệ giữa chu vi hình tròn và đường kính của nó, không phải là nghiệm của bất kỳ phương trình đa thức nào với hệ số nguyên, như Ferdinand von Lindemann đã chứng minh năm 1882. Do đó, tập **số thực** $\\mathbb{R}$ được lấy toàn bộ cùng một lúc: mọi số thập phân vô hạn đều là một số thực, và các số thực lấp đầy đường số mà không có khoảng trống nào. Cuối cùng, căn bậc hai của các số âm thất bại trong $\\mathbb{R}$, và việc đòi hỏi chúng tạo ra $i$ và tập **số phức** $\\mathbb{C}$:

$$\\mathbb{C} = {a + bi : a, b \\in \\mathbb{R}}$$

Mỗi nấc thang chứa nấc thang bên dưới nó:

$$\\mathbb{N} \\subset \\mathbb{Z} \\subset \\mathbb{Q} \\subset \\mathbb{R} \\subset \\mathbb{C}$$

và mỗi nấc thang đạt được theo cùng một cách: bắt buộc một phép toán trước đây bị cấm phải hoạt động.

-----

Điều mà các số phức đánh đổi là **thứ tự**. Giữa các số thực, một số hoặc lớn hơn một số khác hoặc không; nhưng số phức thì không thể sắp thứ tự như vậy. Điều số phức thu nhận được là **không gian**. $i$ nằm ở đâu trên đường số? Không ở đâu cả. Nên $i$ được đặt bên ngoài đường số, như một điểm riêng, nằm 1 đơn vị phía trên số 0. Các số $bi$ (với $b$ thực) tạo thành đường số ảo, cắt đường số thực tại điểm 0.

Hai đường thẳng cắt nhau tại 0 gợi ý về các trục của một mặt phẳng. Vẽ đường số ảo thẳng đứng qua 0, số phức $a + bi$ trở thành điểm $(a, b)$ nằm $a$ đơn vị dọc theo trục thực và $b$ đơn vị thẳng đứng. Caspar Wessel xuất bản hình ảnh này năm 1799 và Jean-Robert Argand năm 1806; Gauss nhận xét rằng sự mơ hồ xung quanh các số này nằm ở tên gọi chứ không nằm ở bản chất của chúng.

-----

### TÊN GỌI (ALIASES)

Quan điểm của Gauss — rằng một cái tên có thể che khuất đối tượng mà nó bọc lấy — áp dụng cho cả các số thuần túy hơn $i$.

Phân số $\\frac{2}{3}$ có nhiều tên: $\\frac{4}{6}, \\frac{6}{9}, \\frac{218}{327}$, và vô số tên khác. Số thập phân $0.666...$ là cách viết tắt của một tổng vô hạn:

$$0.666... = \\frac{6}{10} + \\frac{6}{100} + \\frac{6}{1000} + ... = \\frac{2}{3}$$

Tương tự, $\\frac{1}{9} = 0.111...$, và sau đó:

$$9 \\cdot \\frac{1}{9} = 9 \\times 0.111... \\implies 1 = 0.999...$$

Sự phản đối thông thường là $0.999...$ chỉ suýt soát bằng 1; nhưng thiếu bao nhiêu? Sau $n$ số 9, khoảng cách là $10^{-n}$, và chuỗi vô hạn không dừng lại ở $n$ nào, do đó không còn khoảng cách dương nào tồn tại; hai số có hiệu nhỏ hơn mọi số dương chính là **cùng một số**.

Mọi thứ không phụ thuộc vào cơ số 10. Số có thể được đặt tên theo bất kỳ cơ số nào, và cơ số quan trọng nhất đối với máy tính là **cơ số hai** (hệ nhị phân), với các chữ số duy nhất là 0 và 1.

-----

### KHÔNG THỂ NÓI HẾT (UNSPEAKABLE)

Phép chia dài cho biết số thập phân nào thuộc về phân số. Phép chia cho $q$ chỉ để lại một trong số các số dư có thể có, nên một số dư cuối cùng phải lặp lại: $\\frac{1}{7} = 0.142857142857...$. Các **số hữu tỷ** là các số thập phân tuần hoàn. Các **số vô tỷ** là phần còn lại, các số thập phân không bao giờ dừng hay tuần hoàn, và $\\sqrt{2} = 1.41421356...$ là một trong số đó.

Loại nào phổ biến hơn? Các phân số có vẻ ở khắp mọi nơi; tuy nhiên, các số hữu tỷ lại **không chiếm không gian nào cả**.

Nếu ta liệt kê các phân số từ 0 đến 1 và phủ phân số thứ nhất bằng một khoảng có độ dài $\\frac{\\epsilon}{2}$, phân số thứ hai bằng $\\frac{\\epsilon}{4}$, phân số thứ ba bằng $\\frac{\\epsilon}{8}$, v.v... Tổng độ dài của tất cả các khoảng phủ này tối đa chỉ là:

$$\\frac{\\epsilon}{2} + \\frac{\\epsilon}{4} + \\frac{\\epsilon}{8} + ... = \\epsilon$$

Tất cả các phân số từ 0 đến 1 đều nằm gọn trong một tổng độ dài siêu nhỏ $\\epsilon$. Một điểm được chọn ngẫu nhiên trên đoạn thẳng hầu như không có cơ hội là số hữu tỷ: **hầu như mọi số thực đều là số vô tỷ**.

Hơn thế nữa, mọi cái tên có thể viết ra bằng bất kỳ ngôn ngữ nào đều có thể liệt kê được, và chúng cũng bị phủ bởi một tổng độ dài nhỏ tùy ý. **Hầu như mọi điểm trên đường số đều không có tên.**

-----

### QUY TẮC VÀ TRẬT TỰ (LAW & ORDER)

Lũy thừa bắt đầu như phép nhân lặp lại: $x^n$. Phép nhân các lũy thừa tuân theo quy tắc:

$$x^a x^b = x^{a+b}$$

Bắt buộc quy tắc này phải đúng cho cả $x^0, x^{-1}, x^{1/2}$, ý nghĩa của chúng được quyết định tự nhiên: $x^0 = 1$, $x^{-a} = 1/x^a$, và $x^{1/2} = \\sqrt{x}$. Không ai tự ý chọn những ý nghĩa này: **quy tắc thống trị tất cả**.

Đây là phương pháp của cuốn sách: Mỗi phần toán học xuất hiện như câu trả lời cho một câu hỏi mà các phần trước không thể giải quyết, và mỗi câu trả lời, khi tìm thấy, lại đặt ra một câu hỏi cho riêng nó. Lũy thừa của một tổng trông phức tạp hơn:

$$(a+b)^2 = a^2 + 2ab + b^2$$
$$(a+b)^3 = a^3 + 3a^2b + 3ab^2 + b^3$$

Các chữ cái tuân theo một hình thái rõ ràng, cùng với các hệ số phía trước. Những hệ số này cũng tuân theo các mô hình chặt chẽ.

-----

Select **Save changes** to update this file, or save as a new copy. You can also ask for more edits.
